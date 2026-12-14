from math import log10,ceil

from tkinter import Canvas	#functions of this object are called in these functions, but no canvas is created here
#Monkey-patching these functions in so that we can use either TKinter Canvas or SVG_Canvas for graph generation
def _create_circle(canvas,xcenter,ycenter,radius,fill="black",outline="black",outlineThickness=1):
	return canvas.create_oval(xcenter-radius,ycenter-radius,xcenter+radius,ycenter+radius,outline=outline,width=outlineThickness,fill=fill)
Canvas.create_circle = _create_circle
def _open_group(self):
	pass
Canvas.open_group = _open_group
def _open_groupAttributes(self,groupAttributes):
	pass
Canvas.open_groupAttributes = _open_groupAttributes
Canvas.create_singlelineInGroup = Canvas.create_line
Canvas.create_text_plain = Canvas.create_text

def _create_rectangleInGroup(canvas,*args,cellBG=None,**kwargs):
	return canvas.create_rectangle(*args,**kwargs)
Canvas.create_rectangleInGroup = _create_rectangleInGroup
def _close_group(self):
	pass
Canvas.close_group = _close_group
def _isSVG(self):
	return False
Canvas.isSVG = _isSVG

def svg_drawRect(x,y,w,h,sw=1,stroke="#000000",fill="#ffffff"):
	styledef = f"style=\"fill:{fill};stroke-width:{round(sw,3)};stroke:{stroke}\""
	return f"<rect x=\"{round(x,3)}\" y=\"{round(y,3)}\" width=\"{round(w,3)}\" height=\"{round(h,3)}\" {styledef}/>"

def svg_drawRectInGroup(x,y,w,h,fill=None):
	styledef = "" if fill is None else f"style=\"fill:{fill}\""
	return f"<rect x=\"{round(x,3)}\" y=\"{round(y,3)}\" width=\"{round(w,3)}\" height=\"{round(h,3)}\" {styledef}/>"

def svg_drawLine(x1,y1,x2,y2,col="black",width=1,cap="butt"):
	styledef = f"style=\"stroke-width:{round(width,3)};stroke:{col}"
	capdef = "" if cap=="butt" else f";stroke-linecap:{cap}"	#butt is default
	return f"<path d=\"M {round(x1,3)},{round(y1,3)} {round(x2,3)},{round(y2,3)}\" {styledef}{capdef}\" />"

def svg_drawLineInGroup(x1,y1,x2,y2,):
	return f"<path d=\"M {round(x1,3)},{round(y1,3)} {round(x2,3)},{round(y2,3)}\" />"

def cleanText(text):	#replaces specific characters for the xml/svg file
	return text.replace("&","&amp;").replace("\'","&apos;").replace("\"","&quot;").replace("<","&lt;").replace(">","&gt;")

def svg_drawText(x,y,text,col="black",xanchor=None,yanchor=None,rotation=None,fontsize=12):
	xal="" if xanchor == None else f" text-anchor=\"{xanchor}\""
	yal="" if yanchor == None else f" dominant-baseline=\"{yanchor}\""
	rot="" if rotation == None or rotation==0 else f" transform=\"rotate({rotation},{x},{y})\""
	return f"<text x=\"{x}\" y=\"{y}\"{xal}{yal}{rot} style=\"font-size:{fontsize}px;font-family:Arial\">{cleanText(text)}</text>"

def svg_drawText_plain(x,y,text):	#For text in a group with attributes; makes axes easier to modify
	return f"<text x=\"{x}\" y=\"{y}\">{cleanText(text)}</text>"

capTranslate = {"butt":"butt","projecting":"square","round":"round"}
class SVG_Canvas:
	#A class that implements all used TKinter canvas functions, but instead appends them as SVG-code to the svg-list
	def __init__(self,svg,startx=0,starty=0,width=500,height=500):
		self.svg=svg
		self.startx=startx
		self.starty=starty
		self.width=width
		self.height=height
		self.styles = dict()
		self.indentlevel=0
	def open_group(self):
		self.svg.append("\t"*self.indentlevel+"<g>")
		self.indentlevel+=1
	def open_groupAttributes(self,groupAttributes):
		self.svg.append("\t"*self.indentlevel+f"<g {groupAttributes} >")
		self.indentlevel+=1
	def close_group(self):
		self.indentlevel-=1
		self.svg.append("\t"*self.indentlevel+"</g>")
	def create_text(self,x_y,text="Text",anchor="center",fill="black",font="System 12",angle=0):
		x,y=x_y	#tkinter canvas wants a tuple
		xanchor="middle"
		yanchor="middle"
		if anchor!="center":				#anchor: center, n, s, w, e		#tkinter canvas
			if "n" in anchor: yanchor="hanging"	#yanchor="bottom","middle","hanging"	#svg
			if "s" in anchor: yanchor="bottom"
			if "w" in anchor: xanchor="start"	#xanchor="start","middle","end"		#svg
			if "e" in anchor: xanchor="end"
		self.svg.append("\t"*self.indentlevel+svg_drawText(x,y,text,col=fill,xanchor=xanchor,yanchor=yanchor,rotation=-1*angle,fontsize=int(font.split()[1])*2))
	def create_text_plain(self,x_y,*args,text="Text",**kwargs):
		x,y=x_y
		self.svg.append("\t"*self.indentlevel+svg_drawText_plain(x,y,text))
	def create_line(self,*args,fill="black",width=1,capstyle="butt"):	#x1,y1,x2,y2	// pointList
		#capstyle = butt / projecting / round for tkinter canvas
		if len(args)==4:
			x1,y1,x2,y2 = args
			cap = "butt" if capstyle=="butt" or not capstyle in capTranslate else capTranslate[capstyle]
			self.create_singleline(x1,y1,x2,y2,fill=fill,width=width,cap=cap)
		elif len(args)==1:
			pointList = args[0]
			self.create_polyline(pointList,fill=fill,width=width)
		else:
			print(f"[Draw SVG] Error with line args: {args}")
	def create_singleline(self,x1,y1,x2,y2,fill="black",width=1,cap="butt"):
		styleKey = (fill,fill,width)
		self.svg.append("\t"*self.indentlevel+svg_drawLine(x1,y1,x2,y2,col=fill,width=width,cap=cap))
	def create_singlelineInGroup(self,x1,y1,x2,y2,**kwargs):
		self.svg.append("\t"*self.indentlevel+svg_drawLineInGroup(x1,y1,x2,y2))
	def create_polyline(self,pointList,fill="black",width=1):
		points = " ".join([f"{round(p[0],3)},{round(p[1],3)}" for p in pointList])
		self.svg.append("\t"*self.indentlevel+f"<polyline stroke-width=\"{width}\" stroke=\"{fill}\" fill=\"none\" points=\"{points}\" />")
	def create_rectangle(self,x1,y1,x2,y2,fill="black",outline="black",width=1):
		if fill=="":fill="None"
		self.svg.append("\t"*self.indentlevel+svg_drawRect(x1,min(y1,y2),x2-x1,abs(y2-y1),sw=width,stroke=outline,fill=fill))
	def create_rectangleInGroup(self,x1,y1,x2,y2,fill="black",outline="black",width=1,cellBG=None):
		if fill==cellBG:fill=None #rect with negative height doesnt work, always top-left to bottom right
		self.svg.append("\t"*self.indentlevel+svg_drawRectInGroup(x1,min(y1,y2),x2-x1,abs(y2-y1),fill=fill))
	def create_circle(self,xcenter,ycenter,radius,fill="black",outline="black",outlineThickness=1):
		styleKey = (fill,outline,outlineThickness)
		styledef = f"class=\"{self.styles[styleKey]}" if styleKey in self.styles else f"style=\"fill:{fill}"
		outlinedef = "" if outline=="" else f";stroke-width={outlineThickness};stroke:{outline}"
		self.svg.append("\t"*self.indentlevel+f"<circle cx=\"{round(xcenter,3)}\" cy=\"{round(ycenter,3)}\" r=\"{round(radius,3)}\" />")
	def create_oval(self,x1,y1,x2,y2,outline="black",width=1,fill="black"):	#now unused
		if outline=="":width=0	#in canvas width is pre set, but outline is unset for later highlighting
		t = f"<ellipse style=\"fill:{fill};stroke-width={width};stroke:{outline}\" cx=\"{round(x1+(x2-x1)/2,3)}\" cy=\"{round(y1+(y2-y1)/2,3)}\""
		t+= f" rx=\"{round((x2-x1)/2,3)}\" ry=\"{round((y2-y1)/2,3)}\" />"
		self.svg.append(t)
	def itemconfig(self,itemID,outline="#ff00ff",width="1"):
		pass	#instead of writing to list, could also write to dict and allow re-arranging of items, but it is not necessary
	def tag_raise(self,itemID):	#Implementation of TKinter Canvas tag_raise that doesnt do anything for SVG since *see above*
		pass			#Isnt actually used right now, but may as well stay
	def isSVG(self):	#unused
		return True

axisspacer = 5
markerLength = 10

def canvas_createLegend(canvas,x1,y1,x2,y2,legend,vertical=True,textcolour="black",fontMultiplier=1.0):
	canvas.open_group()
	#canvas.create_rectangle(x1,y1,x2,y2,fill="#ffffff",outline="#000000")
	
	x1+=10
	y1+=10
	
	legendColSize = int(26*fontMultiplier)	#Width/height of rectangle or diameter of circle
	legendaxis_y_step = int(40*fontMultiplier)
	
	canvas.create_text((x1,y1+legendColSize/2),text=str(legend[0]),anchor="w",fill=textcolour,font="System "+str(int(16*fontMultiplier)))
	for i,(col,desc) in enumerate(legend[1]):
		if desc == "esiRNAs":
			canvas.create_rectangle(
				x1, y1+(i+1)*legendaxis_y_step,
				x1+legendColSize, y1+(i+1)*legendaxis_y_step+legendColSize,
				outline=col,width=4*fontMultiplier)
		else:
			canvas.create_rectangle(
				x1, y1+(i+1)*legendaxis_y_step,
				x1+legendColSize, y1+(i+1)*legendaxis_y_step+legendColSize,
				outline=col,fill=col)
		canvas.create_text(
			(x1+legendColSize+5,y1+(i+1)*legendaxis_y_step+0.5*legendColSize),
			text=str(desc),anchor="w",fill=textcolour,font="System "+str(int(12*fontMultiplier)))
	canvas.close_group()

def canvas_createXAxis(canvas,x_xaxisStart,x_xaxisEnd,y_xaxisStart,startv,endv,by,linewidth=2,lineColour="black",fontsize=10,vertical=False):
	canvas.open_group()
	font="System "+str(fontsize)
	#print(f"[Debug][DrawAxisX] Start: {startv}, End: {endv}, By: {by}")
	x1=x_xaxisStart
	y1=y_xaxisStart+axisspacer
	x2=x_xaxisEnd
	canvas.create_line(x1,y1,x2,y1,fill=lineColour,width=linewidth,capstyle="projecting")
	nbreaks=int((endv-startv)/by)+1
	binwidth = (x_xaxisEnd-x_xaxisStart)/(nbreaks-1)
	y2=y_xaxisStart+axisspacer+markerLength
	
	groupAttributes = f"style=\"stroke:{lineColour};stroke-opacity:1;stroke-width:{linewidth};stroke-linecap:square;fill:none;stroke-dasharray:none\""
	canvas.open_groupAttributes(groupAttributes)
	for step in range(0,nbreaks):
		x1=x_xaxisStart + binwidth*step
		x2=x1
		canvas.create_singlelineInGroup(x1,y1,x2,y2,fill=lineColour,width=linewidth,capstyle="projecting")
	canvas.close_group()
	
	xNumberSpacer = linewidth
	groupAttributes = f"text-anchor=\"middle\" dominant-baseline=\"hanging\" style=\"font-size:{fontsize*2}px;font-family:Arial;fill:{lineColour}\""
	if not vertical:canvas.open_groupAttributes(groupAttributes)
	else:canvas.open_group()
	for step in range(0,nbreaks):
		x1=x_xaxisStart + binwidth*step
		xval = round(startv+by*step,3)
		if not vertical:
			canvas.create_text_plain((x1,y2+xNumberSpacer),text=str(xval),anchor="n",fill=lineColour,font=font)	#translates to create_text for TKinter canvas
		else:
			canvas.create_text((x1,y2+xNumberSpacer),text=str(xval),anchor="w",fill=lineColour,font=font,angle=-90)
	canvas.close_group()
	canvas.close_group()

def canvas_createXAxis_breaks(canvas,x_xaxisStart,x_xaxisEnd,y_xaxisStart,breaks=None,linewidth=2,lineColour="black",fontsize=10,vertical=False):
	canvas.open_group()
	font="System "+str(fontsize)
	#print(f"[Debug][DrawAxisX-breaks] Start: {startv}, End: {endv}, By: {by}")
	nbreaks=len(breaks)
	binwidth = (x_xaxisEnd-x_xaxisStart)/(nbreaks)
	x1=x_xaxisStart + binwidth/2
	y1=y_xaxisStart+axisspacer
	x2=x_xaxisEnd - binwidth/2
	canvas.create_line(x1,y1,x2,y1,fill=lineColour,width=linewidth,capstyle="projecting")
	y2=y_xaxisStart+axisspacer+markerLength
	
	groupAttributes = f"style=\"stroke:{lineColour};stroke-opacity:1;stroke-width:{linewidth};stroke-linecap:square;fill:none;stroke-dasharray:none\""
	canvas.open_groupAttributes(groupAttributes)
	for step in range(0,nbreaks):
		x1=x_xaxisStart + binwidth/2 + binwidth*step
		canvas.create_singlelineInGroup(x1,y1,x1,y2,fill=lineColour,width=linewidth,capstyle="projecting")
	canvas.close_group()
	
	xNumberSpacer = linewidth
	groupAttributes = f"text-anchor=\"middle\" dominant-baseline=\"hanging\" style=\"font-size:{fontsize*2}px;font-family:Arial;fill:{lineColour}\""
	if not vertical:canvas.open_groupAttributes(groupAttributes)
	else:canvas.open_group()
	for step in range(0,nbreaks):
		x1=x_xaxisStart + binwidth/2 + binwidth*step
		xval = breaks[step]
		if not vertical:
			canvas.create_text_plain((x1,y2+xNumberSpacer),text=str(xval),anchor="n",fill=lineColour,font=font)
		else:
			canvas.create_text((x1,y2+xNumberSpacer),text=str(xval),anchor="w",fill=lineColour,font=font,angle=-90)
	canvas.close_group()
	canvas.close_group()
		
def canvas_createYAxis(canvas,y_yaxisStart,y_yaxisEnd,x_yaxisStart,startv=None,endv=None,by=None,linewidth=2,yaxisBuffer=20,lineColour="black",fontsize=10):
	#print(f"[Debug][DrawAxisY] Start: {startv}, End: {endv}, By: {by}")
	canvas.open_group()
	x1=x_yaxisStart -axisspacer
	y1=y_yaxisStart
	x2=x1
	y2=y_yaxisEnd
	canvas.create_line(x1,y1,x2,y2,fill=lineColour,width=linewidth,capstyle="projecting")
	font="System "+str(fontsize)
	nbreaks=int((endv-startv)/by)+1
	binwidth = abs(y_yaxisStart-y_yaxisEnd)/(nbreaks-1)
	x1=x_yaxisStart -axisspacer -markerLength
	
	groupAttributes = f"style=\"stroke:{lineColour};stroke-opacity:1;stroke-width:{linewidth};stroke-linecap:square;fill:none;stroke-dasharray:none\""
	canvas.open_groupAttributes(groupAttributes)
	for step in range(0,nbreaks):
		y1=y_yaxisEnd - binwidth*step
		y2=y1
		canvas.create_singlelineInGroup(x1,y1,x2,y2,fill=lineColour,width=linewidth,capstyle="projecting")
	canvas.close_group()
	
	groupAttributes = f"text-anchor=\"end\" dominant-baseline=\"middle\" style=\"font-size:{fontsize*2}px;font-family:Arial;fill:{lineColour}\""
	canvas.open_groupAttributes(groupAttributes)
	for step in range(0,nbreaks):
		y1=y_yaxisEnd - binwidth*step
		yval = round(startv+by*step,3)
		canvas.create_text_plain((x1-linewidth*2,y1),text=str(yval),anchor="e",fill=lineColour,font=font)
	canvas.close_group()
	canvas.close_group()

def canvas_createSplitYAxis(canvas,y_yaxisStart,y_yaxisEnd,x_yaxisStart,startv=None,endv=None,linewidth=2,yaxisBuffer=20,lineColour="black",fontsize=10):
	canvas.open_group()
	
	font="System "+str(fontsize)
	x1=x_yaxisStart -axisspacer
	y1=y_yaxisStart
	x2=x1
	y2=y_yaxisEnd
	splitNbreaks = (endv-startv+1)	#breaks for each part
	nbreaks = splitNbreaks*2+1		#total breaks for top and bottom + spacer line
	binwidth = abs(y_yaxisStart-y_yaxisEnd)/(nbreaks)
	#print("Split YAxis: "+str(splitNbreaks)+" "+str(nbreaks)+" "+str(binwidth)+" "+str(abs(y_yaxisStart-y_yaxisEnd)))
	canvas.create_line(
		x1,y2-(0.5)*binwidth,
		x1,y2-(splitNbreaks-0.5)*binwidth,
		fill=lineColour,width=linewidth,capstyle="projecting")
	canvas.create_line(
		x1,y2-(splitNbreaks+1.5)*binwidth,
		x1,y2-(nbreaks-0.5)*binwidth,
		fill=lineColour,width=linewidth,capstyle="projecting")
	
	x2=x_yaxisStart -axisspacer -markerLength
	for j,i in enumerate([0,splitNbreaks-1,splitNbreaks+1,nbreaks-1]):
		canvas.create_line(
			x1,y2-((i+0.5)*binwidth),
			x2,y2-((i+0.5)*binwidth),
			fill=lineColour,width=linewidth,capstyle="projecting")
		if j%2==0:
			canvas.create_text(
				(x2-linewidth*2,y2-((i+0.5)*binwidth)),
				text=str(startv),anchor="se",fill=lineColour,font=font)
		else:
			canvas.create_text(
				(x2-linewidth*2,y2-((i+0.5)*binwidth)),
				text=str(endv),anchor="ne",fill=lineColour,font=font)
	canvas.close_group()

def canvas_createXLabel(canvas,x_xLabelCenter,y_xLabelStart,xLabelText,fontsize=16,textcolour="black"):
	canvas.create_text((x_xLabelCenter,y_xLabelStart),text=str(xLabelText),anchor="n",fill=textcolour,font="System "+str(fontsize))#+" bold")
	
def canvas_createYLabel(canvas,y_yLabelCenter,x_yLabelStart,yLabelText,fontsize=16,textcolour="black"):
	canvas.create_text((x_yLabelStart,y_yLabelCenter),text=str(yLabelText),anchor="s",fill=textcolour,font="System "+str(fontsize),angle=90)
	
def canvas_createBars(graph,canvas,data,x_dataStart,x_dataSpace,y_dataStart,y_dataSpace,xmin,xmax,ymin,ymax,discreetX=False,barcolours=None,lineColour="black",defBarcol="black",
			highlightpos=set(),highlightColour="#ff00ff"):
	#data = [x,+,-] or [x,+,-,+,-]
	#first +,- is black/background, second is drawn ontop ~~~~
	#colouring is same but colour insted of yvalue
	xdataToPix = x_dataSpace/(xmax-xmin+1) #startv,endv ~ x_dataSpace
	ydataToPix = y_dataSpace/(ymax-ymin)
	
	yzero = y_dataStart + ymax * ydataToPix
	
	graph.xbase = x_dataStart
	graph.yzero = yzero
	graph.y_dataStart = y_dataStart
	graph.y_dataSpace = y_dataSpace
	graph.xdataToPix = xdataToPix
	graph.ydataToPix = ydataToPix
	
	if ymin<0:
		canvas.create_line(x_dataStart,yzero,x_dataStart+x_dataSpace,yzero,fill=lineColour,width=1)
	
	if barcolours is None:
		barcolours = [[lineColour]*len(data[0])-1]*len(data)
	
	bars = [None]*len(data)
	barwidth = max(2,xdataToPix)
	graph.barradius = max(1,xdataToPix/2)
	
	styleDefs=dict()
	styleDefs["b"] = (defBarcol,defBarcol,barwidth)
	canvas.open_group()
	if discreetX:
		canvas.open_group()
		for i,point in enumerate(data):
			xcenter = x_dataStart+(point[0]-xmin)*xdataToPix
			if discreetX:
				xcenter+=xdataToPix/2
			posBars = [None]*(len(point)-1)
			for j in range(len(point)-1,0,-1):
				y1 = yzero - point[j] * ydataToPix * ((j%2)*2-1)
				y2 = yzero
				x1 = xcenter - graph.barradius
				x2 = xcenter + graph.barradius
				posBars[j-1] = canvas.create_rectangle(x1,y1,x2,y2,fill=barcolours[i][j-1][0],outline=barcolours[i][j-1][1])
			bars[i] = posBars
		canvas.close_group()
	else:
		groupAttributes = f"style=\"stroke:{defBarcol};stroke-opacity:1;stroke-width:{barwidth};stroke-linecap:butt;fill:none;stroke-dasharray:none\""
		canvas.open_groupAttributes(groupAttributes)
		for i,point in enumerate(data):
			xcenter = x_dataStart+(point[0]-xmin)*xdataToPix
			posBars = [None]*(len(point)-1)
			for j in range(len(point)-1,len(point)-3,-1):
				if barcolours[i][j-1][0]==defBarcol:
					y1 = yzero - point[j] * ydataToPix * ((j%2)*2-1)
					y2 = yzero
					bar=None
					
					x1 = xcenter
					x2 = x1
					posBars[j-1] = canvas.create_singlelineInGroup(x1,y1,x2,y2,fill=barcolours[i][j-1][0],width=barwidth)
			bars[i] = posBars
		canvas.close_group()
	
		canvas.open_group()
		for i,point in enumerate(data):
			xcenter = x_dataStart+(point[0]-xmin)*xdataToPix
			for j in range(len(point)-1,0,-1):
				if barcolours[i][j-1][0]!=defBarcol:
					y1 = yzero - point[j] * ydataToPix * ((j%2)*2-1)
					y2 = yzero
					bar=None
					x1 = xcenter
					x2 = x1
					bars[i][j-1] = canvas.create_line(x1,y1,x2,y2,fill=barcolours[i][j-1][0],width=barwidth)
		canvas.close_group()
	
	barhighlights = dict()
	if len(highlightpos)>0:
		canvas.open_group()
		for i in highlightpos:
			xcenter = x_dataStart+(data[i][0]-xmin)*xdataToPix
			if discreetX:
				xcenter+=xdataToPix/2
			x1 = xcenter - graph.barradius
			x2 = xcenter + graph.barradius
			y1 = y_dataStart
			y2 = y_dataStart+graph.y_dataSpace
			barhighlights[i] = canvas.create_rectangle(x1,y1,x2,y2,fill="",outline=highlightColour)
		canvas.close_group()
	canvas.close_group()
	return bars,barhighlights

def canvas_createLines(graph,canvas,data,x_dataStart,x_dataSpace,y_dataStart,y_dataSpace,xmin,xmax,ymin,ymax,linewidth=2,lineColours=None,discreetX=False,
		highlightpos=set(),highlightColour="#ff00ff"):
	xdataToPix = x_dataSpace/(xmax-xmin+1)
	ydataToPix = y_dataSpace/(ymax-ymin)
	
	graph.xbase = x_dataStart
	yzero = y_dataStart + ymax * ydataToPix
	graph.yzero = yzero
	graph.xdataToPix = xdataToPix
	graph.y_dataStart = y_dataStart
	graph.y_dataSpace = y_dataSpace
	graph.barradius = max(1,xdataToPix/2)
	
	if ymin<0:
		canvas.create_line(x_dataStart,yzero,x_dataStart+x_dataSpace,yzero,fill="black",width=1)
	
	if lineColours is None:
		lineColours = ["red"]*(len(data[0])-1)
	if discreetX:
		x_dataStart+=xdataToPix/2	#just affects the coords downstream
	lines = [None]*(len(data[0])-1)
	canvas.open_group()
	canvas.open_group()
	for j in range(len(data[0])-1,0,-1):
		coords = [(x_dataStart + (p[0]-xmin) * xdataToPix,yzero - p[j] * ydataToPix * ((j%2)*2-1)) for p in data]
		lines[j-1] = canvas.create_line(coords,fill=lineColours[j-1],width=linewidth)
	canvas.close_group()
	
	barhighlights = dict()
	if len(highlightpos)>0:
		canvas.open_group()
		for i in highlightpos:
			xcenter = x_dataStart+(data[i][0]-xmin)*xdataToPix
			if discreetX:
				xcenter+=xdataToPix/2
			x1 = xcenter - graph.barradius
			x2 = xcenter + graph.barradius
			y1 = y_dataStart
			y2 = y_dataStart+graph.y_dataSpace
			barhighlights[i] = canvas.create_rectangle(x1,y1,x2,y2,fill="",outline=highlightColour)
		canvas.close_group()
	canvas.close_group()
	return lines,barhighlights

def canvas_createPoints(graph,canvas,data,x_dataStart,x_dataSpace,y_dataStart,y_dataSpace,xmin,xmax,ymin,ymax,pointRadius=10,discreetX=False,fillColour="#000000",
				highlightpos=set(),highlightColour="#ff00ff"):
	points = [None]*len(data)
	
	xdataToPix = x_dataSpace/(xmax-xmin)
	ydataToPix = y_dataSpace/(ymax-ymin)
	ybase = y_dataStart+y_dataSpace
	canvas.open_group()
	if xmin<0:
		xzero = x_dataStart-xmin*xdataToPix
		canvas.create_line(xzero,y_dataStart,xzero,y_dataStart+y_dataSpace,fill="black",width=1)
	if ymin<0:
		canvas.create_line(x_dataStart,yzero,x_dataStart+x_dataSpace,yzero,fill="black",width=1)
	
	graph.xbase = x_dataStart
	graph.yzero = ybase
	graph.xdataToPix = xdataToPix
	graph.ydataToPix = ydataToPix
	
	outlineThickness=7
	styleDefs=dict()
	styleDefs["c"] = (fillColour,"",outlineThickness)
	groupAttributes = f"style=\"stroke:none;stroke-opacity:1;stroke-width:{outlineThickness};fill:fillColour\""
	canvas.open_groupAttributes(groupAttributes)
	for i,point in enumerate(data):
		if not i in highlightpos:
			xcenter = x_dataStart+(point[1]-xmin)*xdataToPix
			ycenter = ybase-(point[2]-ymin)*ydataToPix
			point = canvas.create_circle(xcenter,ycenter,pointRadius,fill=fillColour,outline="",outlineThickness=outlineThickness)
			points[i] = (point,xcenter,ycenter)	#(ovalObject,xcenter,ycenter)	#for tkinter canvas
	canvas.close_group()
	
	if len(highlightpos)>0:
		groupAttributes = f"style=\"stroke:{highlightColour};stroke-opacity:1;stroke-width:{outlineThickness};fill:fillColour\""
		canvas.open_groupAttributes(groupAttributes)
		for i,point in enumerate(data):
			if i in highlightpos:
				xcenter = x_dataStart+(point[1]-xmin)*xdataToPix
				ycenter = ybase-(point[2]-ymin)*ydataToPix
				point = canvas.create_circle(xcenter,ycenter,pointRadius,fill=fillColour,outline=highlightColour,outlineThickness=outlineThickness)
				points[i] = (point,xcenter,ycenter)	#(ovalObject,xcenter,ycenter)	#for tkinter canvas
		canvas.close_group()
	canvas.close_group()
	return points

def canvas_createHeatmap(graph,canvas,data,x_dataStart,x_dataSpace,y_dataStart,y_dataSpace,colourscale,xmax,fontMultiplier=1.0,cellBG="#000000",
				highlightpos=set(),highlightColour="#ff00ff"):
	#------------ Data -> cells ---------------------
	cells = [[None]*len(data[0]) for i in range(len(data))]
	
	xvals=len(data)	#xaxis length
	yvals=len(data[0])	#yaxis length
	xdataToPix = x_dataSpace/xmax
	ydataToPix = y_dataSpace/yvals
	y2=y_dataStart+y_dataSpace
	x_dataStart+=xdataToPix/2
	
	graph.xbase = x_dataStart
	graph.yzero = y_dataStart+y_dataSpace
	graph.xdataToPix = xdataToPix
	graph.ydataToPix = ydataToPix
	
	canvas.open_group()
	groupAttributes = f"style=\"fill:{cellBG};stroke-width:1;stroke:black\""
	canvas.open_groupAttributes(groupAttributes)	
	for x,column in enumerate(data):
		for y,value in enumerate(column):
			if (x,y) in highlightpos:continue
			cellColour = getColour(value,colourscale)
			try:
				cells[x][y] = canvas.create_rectangleInGroup(
					x_dataStart+(x)*xdataToPix, y2-(y)*ydataToPix,
					x_dataStart+(x+1)*xdataToPix, y2-(y+1)*ydataToPix,
					fill=cellColour,outline="black",width=1,cellBG=cellBG)
			except Exception as e:
				print("[Draw] Error with cell: "+str(x)+"-"+str(y)+": "+str(value)+" "+str(cellColour))
				print(e)
	canvas.close_group()
	
	if len(highlightpos)>0:
		groupAttributes = f"style=\"fill:{cellBG};stroke-width:3;stroke:#ff00ff\""
		canvas.open_groupAttributes(groupAttributes)	
		for (x,y) in highlightpos:	#draw highlighted cells later, better for SVG compatibility
			cellColour = getColour(data[x][y],colourscale)
			cells[x][y] = canvas.create_rectangleInGroup(
				x_dataStart+(x)*xdataToPix, y2-(y)*ydataToPix,
				x_dataStart+(x+1)*xdataToPix, y2-(y+1)*ydataToPix,
				fill=cellColour,outline="#ff00ff",width=3*fontMultiplier)
			#graph.highlightpositions.add((x,y))
		canvas.close_group()
	canvas.close_group()
	return cells

def canvas_createPlot(graph,canvas,data,width,height,lineColour="black",graphType=None,colourscale=None,scaleFactor=1,fontMultiplier=1.0,
			xlabel=None,ylabel=None,legend=None,x_canvasOffset=0,y_canvasOffset=0,drawBorder=False,pointRadius=10,
			highlightpos=set(),highlightColour="#ff00ff"):	##9f00c5
	
	canvas.open_group()
	if drawBorder:
		canvas.create_rectangle(x_canvasOffset,y_canvasOffset,x_canvasOffset+width,y_canvasOffset+height,outline="#000000",width=2,fill="#ffffff")
	
	#--------------------------------- Graph bounds ---------------------------------
	#buffers depend on fontsize and screen scaling
	titleBuffer=0
	sideTitleBuffer=0
	xlabelBuffer=0
	xaxisBuffer=0
	ylabelBuffer=0
	yaxisBuffer=0
	legendBuffer=0
	yLegendBuffer=0
	title=False
	title=False
	sideTitle=False
	if xlabel is None: xlabel=graph.xlab
	xaxis=True
	if ylabel is None: ylabel=graph.ylab
	yaxis=True
	if legend is None: legend=graph.legend
	topLegend=False
	if title:titleBuffer=50
	if sideTitle:sideTitleBuffer	= int(200*fontMultiplier)
	if xlabel:xlabelBuffer		= int(50*fontMultiplier)
	if xaxis:xaxisBuffer		= int(40*fontMultiplier)
	if graph.xMarks is not None:
		xaxisBuffer+=graph.xMarks[1]
	if ylabel:ylabelBuffer		= int(50*fontMultiplier)
	if yaxis:yaxisBuffer		= int(120*fontMultiplier)
	if legend:legendBuffer		= int(410*fontMultiplier)
	if topLegend:yLegendBuffer	= int(50*fontMultiplier)
	
	x_leftBuffer = 10
	x_rightBuffer = 30
	y_topBuffer = 20
	y_bottomBuffer = 10
	
	x_dataStart = x_canvasOffset +x_leftBuffer +ylabelBuffer +yaxisBuffer	#all is anchored around this!
	x_dataSpace = width -x_leftBuffer -ylabelBuffer -yaxisBuffer -sideTitleBuffer -legendBuffer -x_rightBuffer
	y_dataStart = y_canvasOffset +y_topBuffer +titleBuffer +yLegendBuffer
	y_dataSpace = height -y_topBuffer -titleBuffer -yLegendBuffer -xlabelBuffer -xaxisBuffer -y_bottomBuffer
	
	x_xaxisStart = x_dataStart
	x_xaxisEnd = x_dataStart + x_dataSpace
	y_xaxisStart = y_dataStart + y_dataSpace
	x_xLabelCenter = x_dataStart + x_dataSpace/2
	y_xLabelStart = y_xaxisStart + xaxisBuffer
	
	y_yaxisStart = y_dataStart
	y_yaxisEnd = y_dataStart + y_dataSpace
	x_yaxisStart = x_dataStart			#right most anchor
	y_yLabelCenter = y_yaxisStart + y_dataSpace/2
	x_yLabelStart = x_yaxisStart -yaxisBuffer	#right most anchor
	
	#--------------------------------- Data bounds ---------------------------------
	
	discreetX = len(data)<31
	graph.discreetX = discreetX
	axis_x_min = None
	axis_x_max = None
	if not graphType=="HEAT":
		if graphType=="SCATTER":
			data_x_min = min([point[1] for point in data])
			data_x_max = max([point[1] for point in data])
			data_y_min = abs(min([point[2] for point in data]))
			data_y_max = max([point[2] for point in data])
		else:
			data_x_max = max([point[0] for point in data])
			data_x_min = min([point[0] for point in data])
			data_y_min =-max([max([point[i] for i in range(2,len(point),2)]) for point in data]) if len(data[0])>2 else 0
			data_y_max = max([max([point[i] for i in range(1,len(point),2)]) for point in data])
		
		if discreetX: axis_x_min,axis_x_max,axis_x_step = data_x_min,data_x_max,1
		else: axis_x_min,axis_x_max,axis_x_step = getAxisScale3(data_x_max,minValue=data_x_min)
		
		if graph.globalYScale:axis_y_min,axis_y_max,axis_y_step = graph.axis_y_min,graph.axis_y_max,graph.axis_y_step
		else:axis_y_min,axis_y_max,axis_y_step = getAxisScale3(data_y_max,minValue=data_y_min)
	
	elif graphType=="HEAT":
		data_x_max = len(data)
		data_x_min = 0
		axis_x_min,axis_x_max,axis_x_step = getAxisScale3(data_x_max,minValue=data_x_min)
		axis_y_min = graph.yvals[0]
		axis_y_max = graph.yvals[-1]
		#print(graph.yvals)
	
	#print(f"[Draw] Proper X-Axis bounds: {axis_x_min} {axis_x_max} {axis_x_step}")
	#print(f"[Draw] Proper Y-Axis bounds: {axis_y_min} {axis_y_max} {axis_y_step}")
	
	#--------------------------------- Axes ---------------------------------
	if discreetX:
		breaks = [p[0] for p in data] 
		if not graph.xLabels is None:
			breaks = [graph.xLabels[p[0]] for p in data]
		canvas_createXAxis_breaks(canvas,x_xaxisStart,x_xaxisEnd,y_xaxisStart,breaks=breaks,fontsize=int(10*fontMultiplier),lineColour=lineColour,
			vertical = graph.xMarks is not None)
	else:
		canvas_createXAxis(canvas,x_xaxisStart,x_xaxisEnd,y_xaxisStart,axis_x_min,axis_x_max,axis_x_step,fontsize=int(10*fontMultiplier),lineColour=lineColour,
			vertical = graph.xMarks is not None)
	
	if graphType=="HEAT":#split yaxis for heatmap
		canvas_createSplitYAxis(canvas,y_yaxisStart,y_yaxisEnd,x_yaxisStart,startv=axis_y_min,endv=axis_y_max,linewidth=2,yaxisBuffer=20,
			lineColour=lineColour,fontsize=int(10*fontMultiplier))
	else:
		canvas_createYAxis(canvas,y_yaxisStart,y_yaxisEnd,x_yaxisStart,startv=axis_y_min,endv=axis_y_max,by=axis_y_step,yaxisBuffer=yaxisBuffer,
			lineColour=lineColour,fontsize=int(10*fontMultiplier))	#Count +-, cov+- ???
	
	#--------------------------------- Legend and Labels ---------------------------------
	if not legend is None:
		canvas_createLegend(canvas,x_xaxisEnd,y_yaxisStart,x_xaxisEnd+legendBuffer,y_yaxisEnd,legend,vertical=True,textcolour=lineColour,fontMultiplier=fontMultiplier)
	
	if not xlabel is None:
		canvas_createXLabel(canvas,x_xLabelCenter,y_xLabelStart,xlabel,fontsize=int(16*fontMultiplier),textcolour=lineColour)
	
	if not ylabel is None:
		canvas_createYLabel(canvas,y_yLabelCenter,x_yLabelStart,ylabel,fontsize=int(16*fontMultiplier),textcolour=lineColour)
	
	#--------------------------------- colouring stuff ---------------------------------
	barcolours=None
	if not graphType=="HEAT" and not graph.positionalColouring is None:
		barcolours=[None]*len(data)
		nbarsPerPoint=len(data[0])-1
		for i,point in enumerate(data):
			cols=[None]*nbarsPerPoint
			for j in range(0,nbarsPerPoint):
				if point[0] in graph.positionalColouring[j%2] and j<2:
					cols[j] = [graph.styles[graph.positionalColouring[j%2][point[0]]][0],graph.styles[graph.positionalColouring[j%2][point[0]]][1]]
				else:
					cols[j] = graph.styles["default"]
			barcolours[i]=cols
	
	#--------------------------------- Bounding box of Data ---------------------------------
	if graphType=="BAR" or graphType=="BAR2":
		dataObjects,barhighlights = canvas_createBars(graph,canvas,
			data,x_dataStart,x_dataSpace,y_dataStart,y_dataSpace,
			axis_x_min,axis_x_max,axis_y_min,axis_y_max,
			discreetX=discreetX,barcolours=barcolours,lineColour=lineColour,defBarcol=graph.styles["default"][0],
			highlightpos=highlightpos,highlightColour=highlightColour)
	
	elif graphType=="multiLine":
		if graph.lineColours is None:
			lineColours = ["red","red","green","green","blue","blue"]
		else:
			lineColours = graph.lineColours
		dataObjects,barhighlights = canvas_createLines(graph,canvas,data,
			x_dataStart,x_dataSpace,y_dataStart,y_dataSpace,
			axis_x_min,axis_x_max,axis_y_min,axis_y_max,
			linewidth=5,lineColours=lineColours,discreetX=discreetX,
			highlightpos=highlightpos,highlightColour=highlightColour)
	
	elif graphType=="SCATTER":
		dataObjects = canvas_createPoints(graph,canvas,data,
			x_dataStart,x_dataSpace,y_dataStart,y_dataSpace,
			axis_x_min,axis_x_max,axis_y_min,axis_y_max,
			pointRadius=pointRadius,discreetX=discreetX,fillColour=lineColour,
			highlightpos=highlightpos,highlightColour=highlightColour)
		
	elif graphType=="HEAT":
		dataObjects = canvas_createHeatmap(graph,canvas,data,x_dataStart,x_dataSpace,y_dataStart,y_dataSpace,colourscale,axis_x_max,
			highlightpos=highlightpos,highlightColour=highlightColour)
	
	canvas.close_group()	#graph group end
	
	#--------------------------------- Return objects ---------------------------------
	if graphType=="multiLine" or graphType=="BAR" or graphType=="BAR2":
		return dataObjects,barhighlights
	
	if graphType=="SCATTER"  or graphType=="HEAT":
		return dataObjects,None
	return False

def createBarHighlight(graph,pos):	#Used to create a highlight border around bars	#TODO scale width with os scalefactor!
	x = graph.xbase+pos*graph.xdataToPix
	y1 = graph.y_dataStart
	y2 = graph.y_dataStart+graph.y_dataSpace
	r = graph.barradius+2.5
	barHighlight = graph.canvas.create_rectangle(x-r,y1, x+r,y2, fill="",width=5,outline="#ff00c6")
	return barHighlight

def getColour(value,colourscale):
	if value==-1: return "#ffffff"
	for i,(breakpoint,colour) in enumerate(colourscale):
		if value<=breakpoint:
			if i==0: return getHexColourTuple(colour)
			return interpolateColours(value, colourscale[i-1], colourscale[i])
	return getHexColourTuple(colourscale[-1][1])

def interpolateColours(value, point1, point2):
	r1,g1,b1 = point1[1]
	r2,g2,b2 = point2[1]
	frac = (value-point1[0])/(point2[0]-point1[0])
	r= int(r1+(r2-r1)*frac)
	g= int(g1+(g2-g1)*frac)
	b= int(b1+(b2-b1)*frac)
	return getHexColour(r,g,b)

def interpolateColoursFraction(frac, col1, col2):
	if frac<=0:return col1
	r1,g1,b1 = hexToDec(col1.lower())
	r2,g2,b2 = hexToDec(col2.lower())
	r= int(r1+(r2-r1)*frac)
	g= int(g1+(g2-g1)*frac)
	b= int(b1+(b2-b1)*frac)
	return getHexColour(r,g,b)

hexToDecDict = {"0":0,"1":1,"2":2,"3":3,"4":4,"5":5,"6":6,"7":7,"8":8,"9":9,"a":10,"b":11,"c":12,"d":13,"e":14,"f":15}
def hexToDec(col):
	c=col.removeprefix("#")
	return (hexToDecDict[c[0]]*16+hexToDecDict[c[1]],hexToDecDict[c[2]]*16+hexToDecDict[c[3]],hexToDecDict[c[4]]*16+hexToDecDict[c[5]])
	
def multiplyColour(frac,col):
	if frac<0: return col
	elif frac==0: return "#000000"
	elif frac<1: return interpolateColoursFraction(frac, "#000000", col) 
	elif frac==1: return col
	elif frac<2: return interpolateColoursFraction(frac-1, "#ffffff", col)
	elif frac==2: return "#ffffff"
	else: return col

def getHexColourTuple(colTuple):
	return getHexColour(colTuple[0],colTuple[1],colTuple[2])

decToHex = ["0","1","2","3","4","5","6","7","8","9","a","b","c","d","e","f"]
def getHexColour(r,g,b):
	return "#"+decToHex[int(r/16)]+decToHex[r%16]+decToHex[int(g/16)]+decToHex[g%16]+decToHex[int(b/16)]+decToHex[b%16]

def isHexColour(string):
	string=string.lower()
	if len(string)!=7:return False
	if not string.startswith("#"): return False
	for c in string[1:]:
		if not c in hexToDecDict:
			return False
	return True

def getColourscale(graphData,colourscale_define):
	allvals=list()
	for x,column in enumerate(graphData):
		allvals.extend(column)
	sortedValues = sorted(allvals)
	
	maxval = max([max(column) for column in graphData])
	sumval = sum([sum(column) for column in graphData])
	valcount = len(graphData) * len(graphData[0])
	
	colourscale = list()
	legendDesc = list()
	if not colourscale_define is None:
		for point,colour in colourscale_define:
			val=-1
			if point[0]=="abs":
				val=point[1]
				legendDesc.append((getHexColourTuple(colour),str(val)))
			elif point[0]=="rel":
				if point[1]=="av":
					val=sumval/valcount
					legendDesc.append((getHexColourTuple(colour),str(val)+" (average)"))
				elif point[1]=="max":
					val=maxval
					legendDesc.append((getHexColourTuple(colour),str(val)+" (max)"))
				elif point[1]=="percentile":
					val=sortedValues[int(len(sortedValues)/100*point[2])]
					legendDesc.append((getHexColourTuple(colour),str(val)+" (p"+str(point[2])+")"))
				else:
					print("ERROR: could not find relative definition in colouscale point: "+str(point))
			else:
				print("ERROR: could not find colourscale point type: "+str(point))
			colourscale.append((val,colour))
	return colourscale,legendDesc

def getAxisScale3(maxValue,minValue=0):	#returns start,end,by	#start can be negative
	if minValue>maxValue: return None,None
	allowedStepBase = [50,10,20]
	targetbreaks = 9
	valueRange = maxValue-minValue
	if valueRange==0:
		valueRange=1
		maxValue+=1
	ndigits = ceil(log10(valueRange))
	allowedBorders = [1,2,5]
	marks = list()
	for i in [-2,-1]:
		for v in allowedBorders:
			marks.append(v * 10**(ndigits+i))
	#print(f"[Debug][AxisScale3] {minValue}-{maxValue}: {valueRange}, {marks}")
	
	best_minValue = None
	best_maxValue = None
	best_stepsize = None
	best_nBreaks = 0
	
	for stepSize in marks:
		if minValue==0:
			current_minValue = 0
		else:
			current_minValue = int(stepSize * (int(minValue / stepSize)-(1 if minValue<0 else 0) ))
		current_maxValue = int(stepSize * (int(maxValue / stepSize) + (0 if maxValue % stepSize == 0 else 1)))
		
		nBreaks = (current_maxValue-current_minValue)/stepSize +1
		
		if abs(nBreaks-targetbreaks) < abs(best_nBreaks-targetbreaks):
			best_minValue = current_minValue
			best_maxValue = current_maxValue
			best_stepsize = stepSize
			best_nBreaks = nBreaks
		
	#print(f"[Debug][AxisScale3] BEST: {minValue}-{maxValue}: {best_minValue}-{best_maxValue}, {best_stepsize}")
	return best_minValue,best_maxValue,best_stepsize
