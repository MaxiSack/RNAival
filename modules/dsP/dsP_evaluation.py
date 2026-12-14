
import os.path
from pathlib import Path

from .loadGraphs import loadGraphs
from functions.baseFunctions import getReverseSeq
from iostuff.loadCounts import loadCounts

def writeRNAExpressionStats(main,resultDir,countData,libIDs,bundleTarget,dsP_RNAExpressionGUI = True,dsP_RNAExpressionFile = True):
	if dsP_RNAExpressionGUI or dsP_RNAExpressionFile:
		print("[siGUI] Writing RNA expression stats...",end="")
		header = "libID\tRNA-ID\tpos\tstrand\tlength\tcount\tc/c@len\tc/c@pos\tsequence"
		#if dsP_RNAExpressionGUI:main.writeTextOutput(header)
		for libID in libIDs:
			libText=""
			for annotationID,feature in bundleTarget.annotation.items():
				for part in [0,1]:
					if feature[part] is not None:
						try:
							start = feature[part]["START"]
							length = feature[part]["LENGTH"]
							strand = feature[part]["STRAND"]
							totalOfLength = countData.getLengthCount(libID,0,length)+countData.getLengthCount(libID,1,length)
							count = countData.getReadCount(libID,strand,length,start)
							totalPos = countData.getPosCount(libID,strand,start)
							sequence = bundleTarget.mainSequence[start-1:start+length-1]
							if strand==1:sequence = getReverseSeq(sequence)
							
							stats=[
								libID,
								feature[part]["LABEL"],
								str(start),
								"sense" if strand==0 else "anti",
								str(length),
								str(count),
								str(0 if totalOfLength==0 else round(count/totalOfLength,5)),
								str(0 if totalPos==0 else round(count/totalPos,5)),
								sequence]
							libText+="\n"+"\t".join(stats)
						except Exception as e:
							print(e)
							print("error with esiRNA annotation: "+str(feature[part]))
			
			if dsP_RNAExpressionGUI:main.writeTextOutput("\n"+header+libText)
			if dsP_RNAExpressionFile:
				with open(os.path.join(resultDir,libID+"_esiRNA.tsv"),"w") as esiWriter:
					esiWriter.write(header+libText)
		print("done.")

def writeRNADegradeStats(main,resultDir,countData,libIDs,bundleTarget,dsP_RNADegradeGUI = True,dsP_RNADegradeFile = True,dsP_RNADegrade_min = 15,dsP_RNADegrade_max = 17):
	if dsP_RNADegradeGUI or dsP_RNADegradeFile:
		print("[siGUI] Writing esiRNA degradation stats...",end="")
		for libID in libIDs:
			if dsP_RNADegradeGUI:main.writeTextOutput(f"\n{libID}")
			header = "length"
			for annotationID,feature in bundleTarget.annotation.items():
				for part in [0,1]:
					if feature[part] is not None:
						header+="\t"+feature[part]["LABEL"]+"-5\t"+feature[part]["LABEL"]+"-3"
			
			outText = ""+header
			for length in range(dsP_RNADegrade_max,dsP_RNADegrade_min-1,-1):
				outText+="\n"+str(length)
				for annotationID,feature in bundleTarget.annotation.items():
					for part in [0,1]:
						if feature[part] is not None:
							
							start = feature[part]["START"]
							strand = feature[part]["STRAND"]
							try:
								count5p = countData.getReadCount(libID,strand,length,start)
								count3p = countData.getReadCount(libID,strand,length,start+feature[part]["LENGTH"]-length)
								outText+="\t"+str(count5p)+"\t"+str(count3p)
							except:
								print("error with annotation: "+str(feature[part]))
			
			if dsP_RNADegradeGUI:main.writeTextOutput(outText)
			if dsP_RNADegradeFile:
				with open(os.path.join(resultDir,libID+"_esiRNA_degrade.tsv"),"w") as esiWriter:
					esiWriter.write(outText)
		print("done.")

def getGrouping(main,selectedLibIDs):
	grouping = dict()
	for libID in selectedLibIDs:
		try:
			for target in main.IM.getLib(libID).getCountfiles():	#target = (bundleID,psname)
				if not target[1] == main.IM.getLib(libID).ppt:continue	#only draw the currently selected Parameterset
				if not target[0] == main.IM.getLib(libID).getSelectedTarget():continue	#only draw the currently selected target
				if not target in grouping:grouping[target] = list()
				grouping[target].append(libID)
		except:
			print(f"Error, problem with finding targets for {libID}: {main.IM.getLib(libID).getCountfiles()}")
	return grouping

def loadDataIntoGUI(main,wantedgraphs,selectedLibIDs,colours=None,tableParams=None):
	grouping = getGrouping(main,selectedLibIDs)
		
	#print(f"\n[dsP eval] Groups: \n"+"\n".join([f"{key}:\t{value}" for key,value in sorted(grouping.items())])+"\n")
	for (bundleID,psname),libIDs in sorted(grouping.items()):
		resultDir = os.path.join(main.PM.get("projectPath"),"Graphics",bundleID,psname)
		Path(resultDir).mkdir(parents=True, exist_ok=True)
		#print(f"[Debug][dsP] Group: {bundleID}-{psname}, {libIDs}
		countDir = os.path.join(main.PM.get("projectPath"),"Counts",bundleID,psname)
		countFile = os.path.join(countDir,"$libID_readcounts.tsv")
		#print(f"[dsP eval] Countfile: {countFile}")
		bundleTarget = main.IM.getTarget(bundleID)
		if bundleTarget.mainSeqID is None or bundleTarget.mainSequence is None:	#None if bundle is invalid (because of missing file)
			main.writeWarning(f"Target {bundleID} is invalid, skipping libraries {libIDs}",terminalPrefix="[dsP]")	#skip if target is None (invalid)
			continue
		countData = loadCounts(main,countFile,libIDs,bundleTarget.mainLength)
		if countData is None or countData is False: 
			print("Error, data is None!")
			main.writeError("Error while reading counts from file! {countFile}")
			continue
		
		#---------------------- Prepare graphs -------------------
		for dic in wantedgraphs:
			dic["mainTargetSeqID"] = bundleTarget.mainSeqID	#mainTarget
			dic["bundleID"] = bundleID
			dic["psname"] = psname
		
		if len(wantedgraphs)>0:
			loadGraphs(main,countData,libIDs,wantedgraphs,annotation=bundleTarget.annotation,colours=colours)
			pass
		
		#---------------------- Create tabular output -------------------
		if not tableParams is None:
			writeRNAExpressionStats(main,resultDir,countData,libIDs,bundleTarget,
				dsP_RNAExpressionGUI = tableParams["dsP-RNAExpressionGUI"],
				dsP_RNAExpressionFile = tableParams["dsP-RNAExpressionFile"])
			
			writeRNADegradeStats(main,resultDir,countData,libIDs,bundleTarget,
				dsP_RNADegradeGUI = tableParams["dsP-RNADegradeGUI"],
				dsP_RNADegradeFile = tableParams["dsP-RNADegradeFile"],
				dsP_RNADegrade_min = tableParams["dsP-RNADegrade_min"],
				dsP_RNADegrade_max = tableParams["dsP-RNADegrade_max"])
	return True
