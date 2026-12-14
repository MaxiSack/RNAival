import os.path

def loadFasta(path,main=None):
	print(f"[SeqIO] Loading fasta: {path}")
	if not os.path.isfile(path):
		print(f"[SeqIO] Error, fasta file doesnt exist! {path}")
		if not main is None:
			main.writeError("Error, fasta file doesnt exist! ")
			main.writeError(str(path))
			main.writeError("Re-select the file!")
		return None,None
	seqID=""
	seq=""
	with open(path,"r") as fastareader:
		for line in fastareader:
			if line.startswith(">"):
				if seqID != "":
					print("[SeqIO] Error, fasta contains multiple sequences!")
					if not main is None:
						main.writeError("Error, fasta contains multiple sequences!")
					break
				else:
					seqID=line.strip().split()[0].removeprefix(">")
			else: seq+=line.strip()
	return seqID,seq

def printAnnotation(annotation):
	for annotationID,feature in annotation.items():
		print(f"{annotationID}:")
		if feature[0] is not None:
			#print(f"\tPrimary:\t{feature[0]["LABEL"]},\t{feature[0]["START"]}\ton strand {feature[0]["STRAND"]}\twith length {feature[0]["LENGTH"]};"
			#	+" key:\t{feature[0]["KEY"]}, class:\t{feature[0]["CLASS"]}")
			print(f"\t1: {feature[0]["LABEL"]}\t{feature[0]["START"]}@{feature[0]["STRAND"]}->{feature[0]["LENGTH"]};\t{feature[0]["KEY"]}:{feature[0]["CLASS"]}")
		if feature[1] is not None:
			print(f"\t2: {feature[1]["LABEL"]}\t{feature[1]["START"]}@{feature[1]["STRAND"]}->{feature[1]["LENGTH"]};\t{feature[1]["KEY"]}:{feature[1]["CLASS"]}")

def getAnnotationOrder_onTarget(annotation):	#return list of annotationIDs (keys), sorted by their order on the target
	return [j for i,j in sorted([(v[0]["START"] if v[0] is not None else v[1]["START"],k) for k,v in annotation.items()])]
	
def getAnnotationOrder_alphabetically(annotation):	#return list of annotationIDs (keys), sorted alphabetically
	return sorted(annotation.keys())

def addFeatureToAnnotation(annotation,currentFeature,main=None):
	if len(currentFeature.keys())==0:return
	if "LABEL" not in currentFeature:
		if not main is None:
			main.writeError(f"No label defined for feature {currentFeature}",terminalPrefix="[SeqIO]")
		else:
			print(f"[SeqIO][Error] No label defined for feature {currentFeature}")
		return
	
	if currentFeature["LABEL"].endswith("_"):	#for any singular annotation; this is prefered over no suffix / more explicit
		annotationID = currentFeature["LABEL"].removesuffix("_")
		featureIndex = 0
	elif currentFeature["LABEL"].endswith("_gs"):	#for siRNA duplexes; lowercase is enforced
		annotationID = currentFeature["LABEL"].removesuffix("_gs")
		featureIndex = 0	#primary annotation
	elif currentFeature["LABEL"].endswith("_ps"):
		annotationID = currentFeature["LABEL"].removesuffix("_ps")
		featureIndex = 1	#secondary annotation
	elif currentFeature["LABEL"].endswith("_5p"):	#for miRNAs
		annotationID = currentFeature["LABEL"].removesuffix("_5p")
		featureIndex = 0
	elif currentFeature["LABEL"].endswith("_3p"):
		annotationID = currentFeature["LABEL"].removesuffix("_3p")
		featureIndex = 1
	else:	#catch the rest
		annotationID = currentFeature["LABEL"]
		featureIndex = 0
		
	if annotationID not in annotation:
		annotation[annotationID] = [None,None]
	if annotation[annotationID][featureIndex] is not None:
		if not main is None:
			main.writeError(f"Annotation {annotationID} is already present at priority {featureIndex}!\n{currentFeature}",terminalPrefix="[SeqIO]")
		else:
			print(f"[SeqIO][Error] Annotation {annotationID} is already present at priority {featureIndex}!\n{currentFeature}")
		return
	else:
		annotation[annotationID][featureIndex] = {
					"KEY":currentFeature["KEY"],
					"STRAND":currentFeature["STRAND"],
					"START":currentFeature["START"],
					"LENGTH":currentFeature["LENGTH"],
					"LABEL":currentFeature["LABEL"],
					"CLASS":"NONE" if "CLASS" not in currentFeature else currentFeature["CLASS"],	#can use thise later to filter annotations by siRNA or other
					"DESC":"" if "DESC" not in currentFeature else currentFeature["DESC"]
					}

def loadEMBL(path,main=None):	# path -> data (+optional error reporting in GUI)
	print(f"[SeqIO] Loading embl: {path}")
	if not os.path.isfile(path):
		print(f"[SeqIO] Error, embl file doesnt exist! {path}")
		if not main is None:
			main.writeError("Error, embl file doesnt exist! ")
			main.writeError(str(path))
			main.writeError("Re-select the file!")
		return None,None,None
	sequence=""
	annotation = dict()	#dict of annotationID -> [forward/guide/main,complement/passenger/secondary]
	#[guide, passenger] for siRNAs			# "_gs" & "_ps" for siRNA duplexes
	#[5p, 3p] for miRNAs				# "_5p" & "_3p"
	#[main, None] for singular Annotations		# "_" or no suffix ; All annotations need to be unique
	
	seqID = os.path.basename(path).removesuffix(".embl")
	lastft=""
	with open(path,"r") as emblreader:
		readingSeq=False
		
		currentFeature = dict()	#new Feature dict with keys and values, if they have been set
		for i,line in enumerate(emblreader):
			if line.startswith("FT"):	#Feature
				lsp = line.strip().split()
				if lsp[0] != "FT":
					if not main is None: main.writeError(f"Line {i} starts with \"FT\", but not a space afterwards: {line}",terminalPrefix="[SeqIO]")
					else: print(f"[SeqIO][Error] Line {i} starts with \"FT\", but not a space afterwards: {line}")
					continue
				if lsp[1]=="ncRNA":	#new ncRNA feature
					
					addFeatureToAnnotation(annotation,currentFeature)
					currentFeature = dict()
					
					if len(lsp)<3 or not ".." in lsp[2]:
						if not main is None: main.writeError(f"Line {i} defines a new ncRNA feature, but not the coordinates: {line}",terminalPrefix="[SeqIO]")
						else: print(f"[SeqIO][Error] Line {i} defines a new ncRNA feature, but not the coordinates: {line}")
						continue
					
					coords = lsp[2]
					if "complement" in coords:
						coords = coords.removeprefix("complement(").removesuffix(")")
						start,end = coords.split("..")
						strand=1
					else:
						start,end = coords.split("..")
						strand=0	# 0=sense, 1=antisense
					length = abs(int(end)-int(start))+1
					
					currentFeature["KEY"] = lsp[1]	#always "ncRNA" for us
					currentFeature["STRAND"] = strand
					currentFeature["START"] = int(start)	#start is always the 5' end relativ to the sense strand of the sequence
					currentFeature["LENGTH"] = length
					
				elif lsp[1].startswith("/label="):
					if "STRAND" not in currentFeature or "START" not in currentFeature or "LENGTH" not in currentFeature:
						if not main is None: main.writeError(f"Line {i} defines a label, but no feature has been defined: {line}",terminalPrefix="[SeqIO]")
						else: print(f"[SeqIO][Error] Line {i} defines a label, but no feature has been defined: {line}")
						continue
					
					currentFeature["LABEL"] = lsp[1].removeprefix("/label=").removeprefix("\"").removesuffix("\"")
					if len(lsp)>2:
						currentFeature["DESC"] = " ".join(lsp[2:])
					
				elif lsp[1].startswith("/ncRNA_class="):
					if "STRAND" not in currentFeature or "START" not in currentFeature or "LENGTH" not in currentFeature:
						if not main is None: main.writeError(f"Line {i} defines a class, but no feature has been defined: {line}",terminalPrefix="[SeqIO]")
						else: print(f"[SeqIO][Error] Line {i} defines a label, but no feature has been defined: {line}")
						continue
					
					currentFeature["CLASS"] = lsp[1].removeprefix("/ncRNA_class=").removeprefix("\"").removesuffix("\"")
				elif not lsp[1].startswith("/"):	#catch other annotations
					addFeatureToAnnotation(annotation,currentFeature)
					currentFeature = dict()
					
					if len(lsp)<3 or not ".." in lsp[2]:
						if not main is None: main.writeError(f"Line {i} defines a new ncRNA feature, but not the coordinates: {line}",terminalPrefix="[SeqIO]")
						else: print(f"[SeqIO][Error] Line {i} defines a new ncRNA feature, but not the coordinates: {line}")
						continue
					
					coords = lsp[2]
					if "complement" in coords:
						coords = coords.removeprefix("complement(").removesuffix(")")
						start,end = coords.split("..")
						strand=1
					else:
						start,end = coords.split("..")
						strand=0	# 0=sense, 1=antisense
					length = abs(int(end)-int(start))+1
					
					currentFeature["KEY"] = lsp[1]	#can now be other things
					currentFeature["STRAND"] = strand
					currentFeature["START"] = int(start)	#start is always the 5' end relativ to the sense strand of the sequence
					currentFeature["LENGTH"] = length
					
				
			elif line.startswith("SQ"):
				addFeatureToAnnotation(annotation,currentFeature)
				currentFeature = dict()
				readingSeq=True
			elif line.startswith("  ") and readingSeq:
				lsp =line.strip().split()
				sequence+="".join(lsp[:-1])
				length = int(lsp[-1])
				if len(sequence)!=length:	# warn if length doesnt match description !
					if not main is None:
						main.writeWarning("Sequencelength doesnt match descriptor! "+line.strip(), terminalPrefix="[SeqIO]")
	#printAnnotation(annotation)
	return seqID,sequence,annotation
