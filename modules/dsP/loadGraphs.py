
from iostuff.seqFiles import getAnnotationOrder_onTarget,getAnnotationOrder_alphabetically

from graphs.Combograph import Combograph
from .static import moduleID

def addGraph_LenDist(main,graphDef,libIDs,db,colours=None):
	doPercent=graphDef["percent"]
	graphList = list()
	positionalColouring = [dict(),dict()]
	minL=graphDef["minL"]
	maxL=graphDef["maxL"]
	for length in range(minL,maxL+1):	#colouring queries the xvalue, not index!
		positionalColouring[0][length]="colour_primary_guide"
		positionalColouring[1][length]="colour_primary_passenger"
	
	for libID in libIDs:
		countList = list()
		#print((maxL+1-minL))
		totalReads=0
		for length in range(minL,maxL+1):
			senseSum = db.getLengthCount(libID,0,length)
			asenseSum = db.getLengthCount(libID,1,length)
			countList.append([length,senseSum,asenseSum])
			totalReads+=senseSum+asenseSum
			
		if doPercent:
			totalReads=max(1,totalReads)
			for point in countList:
				point[1] = point[1]/totalReads*100.0
				point[2] = point[2]/totalReads*100.0
		graphList.append((libID,countList))
	
	if "hideLegend" in graphDef:
		legend=None
	else:
		legendLabels = ["forward","reverse"]
		cols = [colours["colour_primary_guide"][0],colours["colour_primary_passenger"][0]]
		legend=("Strand:",[(cols[i],label) for i,label in enumerate(legendLabels)])
	
	graphKey = f"Length-Distribution"+("_percent" if doPercent else "")		#Used for dictionary key and filename
	graphTitle = f"Length-Distribution"								#used as GUI and SVG graph title
	tabName = f"Length-Distribution"+(" (percent)" if doPercent else "")		#Used as tab name
	graph = Combograph(main,graphTitle,graphDef["mainTargetSeqID"]+"_"+graphDef["psname"]+"_"+moduleID,graphType="BAR2",
		legend=legend,positionalColouring=positionalColouring,styles=colours,xlab=graphDef["xlab"],ylab=graphDef["ylab"],
		fileName=graphKey,tabName=tabName)
	graph.addData(graphList,globalYScale=graphDef["globalYScale"])
	graph.bundleID=graphDef["bundleID"]
	graph.psname=graphDef["psname"]
	main.comboGraphs[graphKey+graphDef["bundleID"]+graphDef["psname"]] = graph

def addGraph_annotCount(main,graphDef,libIDs,db,annotation,colours=None):
	if len(annotation.keys())==0:
		main.writeWarning("Graph RNA annotation counts was selected, but the embl contains no annotation.")
		return
	annotationOrder = list()
	if graphDef["order"]=="Position on RNA":
		annotationOrder = getAnnotationOrder_onTarget(annotation)
	elif graphDef["order"]=="Alphabetically":
		annotationOrder = getAnnotationOrder_alphabetically(annotation)
	else:
		print(f"[dsP] Error: undefined annotation order!")
		return
	
	strandDependend = True
	if graphDef["orientation"] =="Strand-dependent":
		strandDependend = True
	elif graphDef["orientation"] =="Main-on-top":
		strandDependend = False
	else:
		print(f"[dsP] Error: undefined annotation orientation!")
		pass
		
	graphList = list()
	xLabels = dict()
	positionalColouring = [dict(),dict()]	#dict of position -> style	#not directly colour, so that its GUI independent
	for libID in libIDs:
		
		countList = [[0,0,0] for i in range(len(annotation.keys()))]
		for i,annotID in enumerate(annotationOrder):
			countList[i][0] = i+1
			for j in [0,1]:
				feature = annotation[annotID][j]
				if feature is None:continue
				strandIndex = feature["STRAND"] if strandDependend else j
				countList[i][strandIndex+1] = db.getReadCount(libID,feature["STRAND"],feature["LENGTH"],feature["START"])
				
				if "pseudo" in feature["LABEL"]: col = "colour_secondary_guide" if j==0 else "colour_secondary_passenger"
				else: col = "colour_primary_guide" if j==0 else "colour_primary_passenger"
				positionalColouring[strandIndex][i+1]=col
				
				xLabels[i+1] = feature["LABEL"]
		
		graphList.append((libID,countList))
	
	if "hideLegend" in graphDef:
		legend=None
	else:
		legendLabels = ["esiRNA guide strand","esiRNA passenger strand","pseudo guide strand","pseudo passenger strand"]	#TODO generalise these?
		cols = [
			colours["colour_primary_guide"][0],
			colours["colour_primary_passenger"][0],
			colours["colour_secondary_guide"][0],
			colours["colour_secondary_passenger"][0]
			]
		legend=("RNA:",[(col,legendLabels[i]) for i,col in enumerate(cols)])
	
	graphKey = "RNA-Counts"
	graphTitle = "RNA Counts"
	tabName = "RNA Counts"
	graph = Combograph(main,graphTitle,graphDef["mainTargetSeqID"]+"_"+graphDef["psname"]+"_"+moduleID,graphType="BAR2",
		legend=legend,positionalColouring=positionalColouring,styles=colours,xlab=None if graphDef["xlab"]=="" else graphDef["xlab"],ylab=graphDef["ylab"],
		fileName=graphKey,tabName=tabName,xMarks = None if not graphDef["verticalAnnot"] else (graphDef["verticalAnnot"],graphDef["verticalBuffer"]))
	if len(graphList)>0:graph.addData(graphList,globalYScale=graphDef["globalYScale"])
	
	graph.bundleID=graphDef["bundleID"]
	graph.psname=graphDef["psname"]
	graph.setXLabels(xLabels,0)
	main.comboGraphs[graphKey+graphDef["bundleID"]+graphDef["psname"]] = graph

def addGraph_singleLengthCounts(main,graphDef,libIDs,db,annotation=None,colours=None):
	doPercent=graphDef["percent"]
	targetLen=graphDef["targetlen"]
	graphList = list()
	
	positionalColouring = [dict(),dict()]	#dict of position -> style	#not directly colour, so that its GUI independent
	
	if annotation is not None:
		for annotationID,features in annotation.items():
			for i in [0,1]:
				if features[i] is None:continue
				if features[i]["LENGTH"]!=targetLen:continue
				if "pseudo" in features[i]["LABEL"]: col = "colour_secondary_guide" if i==0 else "colour_secondary_passenger"
				else: col = "colour_primary_guide" if i==0 else "colour_primary_passenger"
				positionalColouring[features[i]["STRAND"]][features[i]["START"]+((features[i]["STRAND"])*(features[i]["LENGTH"]-1))]=col
	
	for libID in libIDs:		
		total21=0
		countList = [[i,0,0] for i in range(1,db.seqLen+1)]
		for spos in range(1,db.seqLen+1):
			countList[spos-1][1]=db.getReadCount(libID,0,targetLen,spos)
			if spos>=targetLen:countList[spos-1][2]=db.getReadCount(libID,1,targetLen,spos-targetLen+1)
			total21+=db.getReadCount(libID,0,targetLen,spos)+db.getReadCount(libID,1,targetLen,spos-targetLen+1)
		if doPercent:
			total21=max(1,total21)
			for point in countList:
				point[1] = point[1]/total21*100.0
				point[2] = point[2]/total21*100.0
		graphList.append((libID,countList))
	
	if "hideLegend" in graphDef:
		legend=None
	else:
		if len(positionalColouring[0])+len(positionalColouring[1])>0:
			legendLabels = ["esiRNA guide strand","esiRNA passenger strand","pseudo guide strand","pseudo passenger strand"]
			cols = [
				colours["colour_primary_guide"][0],
				colours["colour_primary_passenger"][0],
				colours["colour_secondary_guide"][0],
				colours["colour_secondary_passenger"][0]
				]
			legend=("Read start-position:",[(col,legendLabels[i]) for i,col in enumerate(cols)])
		else:
			legend=None
	
	graphKey = f"Read-Counts-{targetLen}"+("_percent" if doPercent else "")
	graphTitle = f"Read Counts of {targetLen}-nt long reads"
	tabName = f"Read Counts {targetLen}"+(" (percent)" if doPercent else "")
	graph = Combograph(main,graphTitle,graphDef["mainTargetSeqID"]+"_"+graphDef["psname"]+"_"+moduleID,graphType="BAR2",
		legend=legend,positionalColouring=positionalColouring,styles=colours,xlab=graphDef["xlab"],ylab=graphDef["ylab"],
		fileName=graphKey,tabName=tabName)
	graph.addData(graphList,globalYScale=graphDef["globalYScale"])
	graph.bundleID=graphDef["bundleID"]
	graph.psname=graphDef["psname"]
	main.comboGraphs[graphKey+graphDef["bundleID"]+graphDef["psname"]] = graph

def addGraph_singleLengthCoverage(main,graphDef,libIDs,db,annotation=None,colours=None):
	targetLen=graphDef["targetlen"]
	
	positionalColouring = [dict(),dict()]	#dict of position -> style	#not directly colour, so that its GUI independent
	annotatedPositions = [set(),set()]
	if annotation is not None:
		for annotationID,features in annotation.items():
			for i in [0,1]:
				if features[i] is None:continue
				if features[i]["LENGTH"]!=targetLen:continue
				annotatedPositions[features[i]["STRAND"]].add(features[i]["START"]+((features[i]["STRAND"])*(features[i]["LENGTH"]-1)))
				if "pseudo" in features[i]["LABEL"]: col = "colour_secondary_guide" if i==0 else "colour_secondary_passenger"
				else: col = "colour_primary_guide" if i==0 else "colour_primary_passenger"
				for c in range(features[i]["LENGTH"]):positionalColouring[features[i]["STRAND"]][features[i]["START"]+c]=col
	
	graphList = list()
	for libID in libIDs:
		coverage = [[i,0,0,0,0] for i in range(1,db.seqLen+1)]	#per position
		for spos in range(1,db.seqLen+1):
			senseCount = db.getReadCount(libID,0,targetLen,spos)
			if senseCount>0:
				for cpos in range(spos,spos+targetLen):coverage[cpos-1][3]+=senseCount
				if spos in annotatedPositions[0]:
					for cpos in range(spos,spos+targetLen):coverage[cpos-1][1]+=senseCount
			
			revCount = db.getReadCount(libID,1,targetLen,spos)
			if revCount>0:
				for cpos in range(spos,spos+targetLen): coverage[cpos-1][4]+=revCount
				if spos+targetLen-1 in annotatedPositions[1]:
					for cpos in range(spos,spos+targetLen): coverage[cpos-1][2]+=revCount
		graphList.append((libID,coverage))
	
	if "hideLegend" in graphDef:
		legend=None
	else:
		if len(positionalColouring[0])+len(positionalColouring[1])>0:
			legendLabels = ["esiRNA guide strand","esiRNA passenger strand","pseudo guide strand","pseudo passenger strand"]
			cols = [
				colours["colour_primary_guide"][0],
				colours["colour_primary_passenger"][0],
				colours["colour_secondary_guide"][0],
				colours["colour_secondary_passenger"][0]
			]
			ledDesc = [("black",str(targetLen)+"nt reads")]
			ledDesc.extend([(col,legendLabels[i]) for i,col in enumerate(cols)])
			legend=("Coverage:",ledDesc)
		else:
			legend=("Coverage:",[("black",str(targetLen)+"nt reads")])
	
	graphKey = f"Coverage-{targetLen}"
	graphTitle = f"Coverage of {targetLen}-nt long reads"
	tabName = f"Coverage {targetLen}"
	graph = Combograph(main,graphTitle,graphDef["mainTargetSeqID"]+"_"+graphDef["psname"]+"_"+moduleID,graphType="BAR2",
		legend=legend,positionalColouring=positionalColouring,styles=colours,xlab=graphDef["xlab"],ylab=graphDef["ylab"],
		fileName=graphKey,tabName=tabName)
	graph.addData(graphList,globalYScale=graphDef["globalYScale"])
	graph.bundleID=graphDef["bundleID"]
	graph.psname=graphDef["psname"]
	main.comboGraphs[graphKey+graphDef["bundleID"]+graphDef["psname"]] = graph

def addGraph_multiLengthCoverage(main,graphDef,libIDs,db):
	targetLengths=[int(p[0]) for p in graphDef["targets"]]
	graphList = list()
	for libID in libIDs:
		coverage = [[0]*(len(targetLengths)*2+1) for i in range(1,db.seqLen+1)]	#per position
		for i in range(1,db.seqLen+1):
			coverage[i-1][0] = i
		for i,targetLen in enumerate(targetLengths):
			for spos in range(1,db.seqLen+1):
				senseCount = db.getReadCount(libID,0,targetLen,spos)
				if senseCount>0:
					for cpos in range(spos,spos+targetLen):coverage[cpos-1][i*2+1]+=senseCount
				
				revCount = db.getReadCount(libID,1,targetLen,spos)
				if revCount>0:
					for cpos in range(spos,spos+targetLen): coverage[cpos-1][i*2+2]+=revCount
		graphList.append((libID,coverage))
	
	if "hideLegend" in graphDef:
		legend=None
	else:
		legend=("Coverage:",[(p[1],str(p[0])+"nt") for p in graphDef["targets"]])
	
	lineColours = [graphDef["targets"][int(i/2)][1] for i in range(len(targetLengths)*2)]
	graphKey = f"MultiCoverage_"+"".join(["l"+str(l) for l in targetLengths])
	graphTitle = f"Coverage of multiple lengths"
	tabName = f"MultiCoverage"
	graph = Combograph(main,graphTitle,graphDef["mainTargetSeqID"]+"_"+graphDef["psname"]+"_"+moduleID,graphType="multiLine",
		legend=legend,xlab=graphDef["xlab"],ylab=graphDef["ylab"],lineColours=lineColours,
		fileName=graphKey,tabName=tabName)
	graph.addData(graphList,globalYScale=graphDef["globalYScale"])
	graph.bundleID=graphDef["bundleID"]
	graph.psname=graphDef["psname"]
	main.comboGraphs[graphKey+graphDef["bundleID"]+graphDef["psname"]] = graph

def addGraph_coverage(main,graphDef,libIDs,db):	#Unused
	graphList = list()
	for libID in libIDs:
		coverage = [[i,0,0,0,0] for i in range(1,db.seqLen+1)]	#per position
		for targetLen in range(15,30):	# use parameters for this # is not use anymore / right now
			for spos in range(1,db.seqLen+1):
				if db.getReadCount(libID,0,targetLen,spos)>0:
					for cpos in range(spos,spos+targetLen):
						coverage[cpos-1][3]+=db.getReadCount(libID,0,targetLen,spos)
				if db.getReadCount(libID,1,targetLen,spos)>0:
					for cpos in range(spos,spos+targetLen):
						coverage[cpos-1][4]+=db.getReadCount(libID,1,targetLen,spos)
				
		graphList.append((libID,coverage))
	
	graphKey = f"FullCoverage"
	graphTitle = f"Coverage over all lengths"
	tabName = f"Full Coverage"
	graph = Combograph(main,graphTitle,graphDef["mainTargetSeqID"]+"_"+graphDef["psname"]+"_"+moduleID,graphType="BAR2",
		xlab=graphDef["xlab"],ylab=graphDef["ylab"],
		fileName=graphKey,tabName=tabName)
	graph.addData(graphList,globalYScale=graphDef["globalYScale"])
	graph.bundleID=graphDef["bundleID"]
	graph.psname=graphDef["psname"]
	main.comboGraphs[graphKey+graphDef["bundleID"]+graphDef["psname"]] = graph

def addGraph_heatmap(main,graphDef,libIDs,db,annotation=None,colours=None):
	
	graphList = list()
	highlightEsis=graphDef["highlightEsis"]
	highlightFrames=graphDef["highlightFrames"]
	minL=graphDef["minLen"]
	maxL=graphDef["maxLen"]
	midpointPercentile=graphDef["middlePercentile"]
	
	if db.seqLen <= maxL:
		main.writeWarning("Heatmap selected, but target length is too short.")
		return
	
	for libID in libIDs:
		heatmap = list()	#pos x [rev,-1,for]
		lengthList = list(range(minL,maxL+1))
		lengthList.append(-1)
		lengthList.extend(list(range(minL,maxL+1)))
		posList = list(range(1,db.seqLen+1))
		for spos in range(1,db.seqLen+1):
			posCounts = [db.getReadCount(libID,1,targetLen,spos+1-targetLen) for targetLen in range(minL,maxL+1)]
			posCounts.append(-1)
			posCounts.extend([db.getReadCount(libID,0,targetLen,spos) for targetLen in range(minL,maxL+1)])
			heatmap.append(posCounts)
		heatGraph = [heatmap,lengthList,posList]
		graphList.append((libID,heatGraph))
	
	highlighting = set()	#set of (pos,len)	#heatmap doesnt use colouring and instead directly highlights/pre-selects the cells
	#TODO could also make highlighting separate form colouring and then change the outline when highlighted...
	#positionalColouring = ...
	if annotation is not None:
		for annotationID,features in annotation.items():
			for i in [0,1]:
				if features[i] is None:continue
				features[i]["LENGTH"]
				index = features[i]["START"]+((features[i]["STRAND"])*(features[i]["LENGTH"]-1))-1
				if features[i]["STRAND"]==0:
					highlighting.add((index,features[i]["LENGTH"]+maxL+1-minL-minL+1))
				else:
					highlighting.add((index,features[i]["LENGTH"]-minL))
	
	for length in highlightFrames:
		for i in range(0,db.seqLen,length):
			highlighting.add((i+2,length+maxL+1-minL-minL+1))
			highlighting.add((db.seqLen-i-3,length-minL))
	
	#Legend is generated from the colourscale
	colourscale_define = [(("abs",0),(0,0,0)), (("abs",1),(0,0,100)), (("rel","percentile",midpointPercentile),(0,255,255)), (("rel","max"),(255,0,0))]
	
	graphKey = f"Heatmap"
	graphTitle = f"Heatmap over all lengths and positions"
	tabName = f"Heatmap"
	graph = Combograph(main,graphTitle,graphDef["mainTargetSeqID"]+"_"+graphDef["psname"]+"_"+moduleID,graphType="HEAT",
		legend=None,styles=colours,xlab=graphDef["xlab"],ylab=graphDef["ylab"],
		fileName=graphKey,tabName=tabName,preSelectedPoints=highlighting)
	graph.bundleID=graphDef["bundleID"]
	graph.psname=graphDef["psname"]
	graph.addData(graphList,colourscale_define=colourscale_define)
	main.comboGraphs[graphKey+graphDef["bundleID"]+graphDef["psname"]] = graph

def getGraphKey(graphDef):
	if graphDef[0]=="startPos":
		doPercent=graphDef["percent"]
		targetLen=graphDef["targetlen"]
		graphKey = f"Read-Counts-{targetLen}"+("_percent" if doPercent else "")
	elif graphDef[0]=="singleCov":
		targetLen=graphDef["targetlen"]
		graphKey = f"Coverage-{targetLen}"
	elif graphDef[0]=="multiCov":
		targetLengths=[int(p[0]) for p in graphDef["targets"]]
		graphKey = f"MultiCoverage_"+"".join(["l"+str(l) for l in targetLengths])
	return graphKey

def loadGraphs(main,db,libIDs,wantedgraphs,annotation=None,colours=None):
	for graphDef in wantedgraphs:	#create grpahs based on the data
		if graphDef[0]=="lendist":
			addGraph_LenDist(main,graphDef,libIDs,db,colours=colours)
		elif graphDef[0]=="annotCount":
			if not annotation is None:
				addGraph_annotCount(main,graphDef,libIDs,db,annotation,colours=colours)
		elif graphDef[0]=="startPos":
			addGraph_singleLengthCounts(main,graphDef,libIDs,db,annotation=annotation,colours=colours)
		elif graphDef[0]=="singleCov":
			addGraph_singleLengthCoverage(main,graphDef,libIDs,db,annotation=annotation,colours=colours)
		elif graphDef[0]=="multiCov":
			addGraph_multiLengthCoverage(main,graphDef,libIDs,db)
		elif graphDef[0]=="heapmap":
			addGraph_heatmap(main,graphDef,libIDs,db,annotation=annotation,colours=colours)
		elif graphDef[0]=="coverageAll":
			addGraph_coverage(main,graphDef,libIDs,db)
		else:
			main.writeError(f"Unknown graph type: {graphDef[0]}",terminalPrefix="[dsP module]")
	
	connectGraphs = {"startPos","singleCov","multiCov"}
	for graphDef in [g for g in wantedgraphs if g[0] in connectGraphs]:		#connecting all of these grphs afterwards
		for graphDef2 in [g for g in wantedgraphs if g[0] in connectGraphs]:	#doesnt care about different lengths between single-length coverage
			main.comboGraphs[getGraphKey(graphDef)+graphDef["bundleID"]+graphDef["psname"]].addConnectedGraph(
				main.comboGraphs[getGraphKey(graphDef2)+graphDef2["bundleID"]+graphDef2["psname"]])

