"""Vector artwork for DecoLibre. Use Pycairo, PangoCairo and Nunito Sans."""
import cairo
import gi
import io
import math
import random
import zipfile
from pathlib import Path

gi.require_version("Pango","1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Pango, PangoCairo

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / 'android/res/drawable-nodpi'
BRAND = ROOT / 'brand'
MINT = '54f5d1'
NAVY = '071321'


def rgb(h):
    return tuple(int(h[i:i+2],16)/255 for i in (0,2,4))


def color(c, h, a=1):
    c.set_source_rgba(*rgb(h),a)


def fade(c, xy, stops):
    g = cairo.LinearGradient(*xy)
    for n, h in stops:
        g.add_color_stop_rgb(n,*rgb(h))
    c.set_source(g)


def text(c, word, weight, size, x, y, fill):
    layout = PangoCairo.create_layout(c)
    desc = Pango.FontDescription.from_string("Nunito Sans " + weight)
    desc.set_absolute_size(size * Pango.SCALE)
    layout.set_font_description(desc)
    layout.set_text(word,-1)
    color(c,fill)
    c.move_to(x,y - layout.get_baseline()/Pango.SCALE)
    PangoCairo.layout_path(c,layout)
    c.fill()
    return layout.get_pixel_size()[0]


def mark(c, x, y, size):
    c.save()
    c.translate(x,y)
    c.scale(size/100,size/100)
    # A D with a triangle in negative space and an open, folded lower stroke.
    fade(c,(15,4,84,91),[(0,'8effce'),(.5,'42efce'),(1,'00afd8')])
    c.move_to(7,20)
    c.curve_to(7,9,13,4,24,4)
    c.line_to(45,4)
    c.curve_to(111,4,111,96,45,96)
    c.line_to(17,96)
    c.curve_to(10,96,8,89,15,85)
    c.line_to(67,54)
    c.curve_to(71,52,71,48,67,46)
    c.line_to(34,27)
    c.curve_to(30,25,27,27,27,31)
    c.line_to(27,60)
    c.line_to(7,72)
    c.close_path()
    c.fill()
    fade(c,(7,71,54,49),[(0,'199ddc'),(1,'52f9ce')])
    c.move_to(7,72)
    c.line_to(27,60)
    c.line_to(27,39)
    c.line_to(48,51)
    c.curve_to(51,53,51,56,48,58)
    c.line_to(14,78)
    c.curve_to(10,80,7,79,7,72)
    c.fill()
    c.restore()


def logo(c, x, y, scale=1):
    c.save()
    c.translate(x,y)
    c.scale(scale,scale)
    mark(c,0,0,100)
    w = text(c,"Deco","Heavy",82,108,79,'ffffff')
    text(c,"Libre","Bold",82,108+w,79,MINT)
    c.restore()


def canvas(w,h):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h)
    return s,cairo.Context(s)


def landscape(c):
    fade(c,(0,0,0,720),[(0,'051023'),(.21,'13305a'),(.37,'226989'),(.50,'63c6bd'),(.8,'0c243b'),(1,NAVY)])
    c.paint()
    rnd=random.Random(18)
    for i in range(170):
        x,y=rnd.uniform(0,1280),rnd.uniform(0,220)
        color(c,'ffffff',rnd.uniform(.08,.73))
        c.arc(x,y,rnd.uniform(.35,1.15),0,math.tau)
        c.fill()
    for x,y,w in [(944,205,206),(942,208,120)]:
        glow=cairo.RadialGradient(x,y,0,x,y,w)
        glow.add_color_stop_rgba(0,.48,1,.9,.45)
        glow.add_color_stop_rgba(1,.28,.94,.87,0)
        c.set_source(glow)
        c.paint()
    color(c,'d2ffed')
    c.arc(943,205,51,0,math.tau)
    c.fill()
    # Layered mountain ridges with deterministic contours.
    for layer,(col,points) in enumerate([
        ('32768a',[235,220,272,212,252,210,250,188,236,264,242,183,235,141,176,142,174]),
        ('20516c',[209,232,204,256,224,264,247,284,236,214,264,286,248,218,238,201,163]),
        ('113452',[185,208,244,232,269,252,314,290,304,264,296,262,283,254,206,218,179]),
        ('0b2038',[227,246,263,278,252,285,302,326,314,339,315,301,275,282,259,238,220]),
        (NAVY,[268,285,286,306,311,331,363,358,348,371,342,353,339,315,298,288,275])]):
        color(c,col)
        c.move_to(0,720)
        for x in range(1280):
            n=x//80
            y=points[n]+(points[n+1]-points[n])*(x%80)/80
            y+=3*math.sin(x*.08+layer)+1.5*math.sin(x*.19)+rnd.uniform(-1,1)
            c.line_to(x,y)
            if layer>=3 and rnd.random()<.29:
                h=rnd.uniform(5,26)*(1 if layer==4 else .5)
                c.line_to(x+2,y-h)
                c.line_to(x+4,y)
        c.line_to(1280,720)
        c.fill()
    g=cairo.LinearGradient(0,0,800,0)
    g.add_color_stop_rgba(0,*rgb(NAVY),.88)
    g.add_color_stop_rgba(1,*rgb(NAVY),0)
    c.set_source(g)
    c.paint()


def render():
    s,c=canvas(1280,720)
    landscape(c)
    s.write_to_png(str(RES/'horizon.png'))
    s,c=canvas(520,108)
    logo(c,0,4)
    s.write_to_png(str(RES/'wordmark.png'))
    with cairo.SVGSurface(str(BRAND/'decolibre.svg'), 520,108) as s:
        logo(cairo.Context(s),0,4)
    s,c=canvas(192,192)
    color(c,NAVY)
    c.paint()
    mark(c,14,14,164)
    s.write_to_png(str(RES/'deco_icon.png'))
    s,c=canvas(320,180)
    color(c,NAVY)
    c.paint()
    logo(c,23,63,.53)
    s.write_to_png(str(RES.parent/'drawable-xhdpi/deco_banner.png'))
    s,c=canvas(1280,300)
    landscape(c)
    logo(c,70,93,1.14)
    s.write_to_png(str(BRAND/'header.png'))
    with zipfile.ZipFile(ROOT/'system/media/bootanimation.zip','w',compression=zipfile.ZIP_STORED) as z:
        def put(name,data):
            z.writestr(zipfile.ZipInfo(name),data)
        put('desc.txt','640 180 20\nc 1 0 part0\np 0 8 part1\n')
        for i in range(41):
            s,c=canvas(640,180)
            color(c,'000000')
            c.paint()
            c.push_group()
            t=min(1,i/10)
            logo(c,60,36+14*(1-t)**2)
            c.pop_group_to_source()
            c.paint_with_alpha(t*min(1,(40-i)/7))
            if i==40:
                text(c,'Android para TV','Bold',46,143,105,'ffffff')
            buf=io.BytesIO()
            s.write_to_png(buf)
            put('part1/000.png' if i==40 else f'part0/{i:03d}.png',buf.getvalue())


if __name__=='__main__':
    render()
