"""Compile the shared Candy wordmark and typography for the ARM boot programs."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sys

def generate(wordmark,font,header,early):
    canvas=Image.new("RGB",(640,640),"black")
    logo=Image.open(wordmark).convert("RGBA")
    assert logo.size==(520,108)
    canvas.paste(logo,(60,225),logo)
    d=ImageDraw.Draw(canvas)
    def text(x,y,label,size,color):
        d.text((x,y),label,color,anchor="mm",font=ImageFont.truetype(font,size))
    text(320,142,"C A N D Y    /    0 . 2",19,"#76edd1")
    text(296,397,"Iniciando",30,"#ededf1")
    text(320,597,"Powered by Android",23,"#adadb7")
    if early:
        for i in range(3):
            x=378+16*i
            d.ellipse((x-4,399,x+4,407),fill="#888888")
    header.write_text("#define HEIGHT 640\n#define DOT_X 698\n#define DOT_Y 443\n"+
        "static const unsigned char rgb[]={"+",".join(map(str,canvas.tobytes()))+"};\n")
if __name__=="__main__":
    generate(sys.argv[1],sys.argv[2],Path(sys.argv[3]),sys.argv[4]=="early")
