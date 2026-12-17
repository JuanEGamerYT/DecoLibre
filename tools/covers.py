"""Original 16:9 category covers, rendered locally with Cairo."""
import math
import random
from art import canvas, color, fade, RES, landscape


def disc(c,x,y,r,h):
    color(c,h)
    c.arc(x,y,r,0,2*math.pi)
    c.fill()


def poly(c,h,*points):
    color(c,h)
    c.move_to(*points[0])
    for point in points[1:]:
        c.line_to(*point)
    c.close_path()
    c.fill()


def render():
    for i,name in enumerate(['andes','space','beats','sea','city','wild']):
        s,c=canvas(512,288)
        rnd=random.Random(i)
        def r(lo,hi):
            return rnd.uniform(lo,hi)
        if i==0:
            fade(c,(0,0,0,225),[(0,'245089'),(.7,'feb18e'),(1,'ffd494')])
            c.paint()
            disc(c,150,108,48,'fff0bd')
            for x,y,w in [(58,99,156),(186,107,137),(437,77,150),(301,24,181)]:
                poly(c,'465077',(x-w,y+139),(x-w*.48,y+59),(x-w*.37,y+61),(x,y),(x+w,y+140))
                poly(c,'ffc8a2',(x-w*.65,y+84),(x-w*.48,y+59),(x-w*.37,y+61),(x,y),(x+w*.32,y+45),(x+4,y+27),(x+14,y+67),(x-14,y+46),(x-39,y+92),(x-27,y+49))
                poly(c,'323752',(x,y),(x+w,y+139),(x+32,y+96),(x+58,y+88))
            poly(c,'192a47',(0,103),(168,191),(347,161),(512,100),(512,288),(0,288))
            poly(c,'65abb2',(75,288),(233,206),(159,194),(281,173),(243,192),(372,215),(276,288))
            for x in range(512):
                if x<140 or x>395:
                    y=145+r(0,38)+50*math.sin(x/140)
                    poly(c,'0f2137',(x-10,288),(x,y),(x+10,288))
        if i==1:
            fade(c,(0,0,500,300),[(0,'131538'),(.6,'69378e'),(1,'ee7575')])
            c.paint()
            for j in range(310):
                disc(c,r(0,512),r(0,280),r(.2,1.15),'ffedf9')
            c.save()
            c.translate(290,119)
            c.rotate(-.32)
            c.scale(1,.2)
            for rad,w,h in [(194,7,'e293ac'),(174,17,'ffd2bb'),(154,4,'f7caad'),(210,3,'ffefe2')]:
                c.arc(0,0,rad,0,math.tau)
                color(c,h)
                c.set_line_width(w)
                c.stroke()
            c.restore()
            fade(c,(260,32,324,201),[(0,'fff6c9'),(.25,'f79880'),(.67,'af4c81'),(1,'522b66')])
            c.arc(290,119,86,0,math.tau)
            c.fill()
            c.save()
            c.translate(290,119)
            c.rotate(-.32)
            c.scale(1,.2)
            for rad,w,h in [(194,7,'e293ac'),(174,17,'ffd2bb'),(154,4,'f7caad'),(210,3,'ffefe2')]:
                c.arc(0,0,rad,0,math.pi)
                color(c,h)
                c.set_line_width(w)
                c.stroke()
            c.restore()
            disc(c,81,75,17,'e7a5ca')
            disc(c,76,79,15,'473066')
        if i==2:
            fade(c,(0,0,0,240),[(0,'522171'),(.44,'df4893'),(.8,'ff8266'),(1,'43154c')])
            c.paint()
            disc(c,292,128,91,'ffdb79')
            for j in range(9):
                color(c,'fb686d')
                c.rectangle(195,93+13*j,193,1+j)
                c.fill()
            for j in range(33):
                x=j*17
                h=r(122,179)
                poly(c,'62205e',(x,h),(x+17,h),(x+17,260),(x,260))
            for x,y,z in [(80,45,1.3),(478,87,1),(410,148,.6),(143,130,.7)]:
                c.save()
                c.translate(x,y)
                c.scale(z,z)
                poly(c,'221638',(0,0),(12,230),(24,230),(5,0))
                for angle in [-2.8,-2,-1.2,-.4,.5,1.2,2,2.65]:
                    c.save()
                    c.rotate(angle)
                    color(c,'221638')
                    c.move_to(0,0)
                    c.curve_to(29,-25,68,-10,89,29)
                    c.curve_to(63,7,49,15,0,0)
                    c.fill()
                    c.restore()
                c.restore()
        if i==3:
            fade(c,(0,0,0,288),[(0,'057dbe'),(.57,'87e6de'),(.58,'1488a6'),(1,'164068')])
            c.paint()
            disc(c,395,74,34,'fff6bc')
            for j in range(220):
                color(c,'b8f7df',r(.1,.6))
                c.rectangle(r(0,512),r(170,280),r(3,44),r(1,3))
                c.fill()
            poly(c,'fef5df',(230,167),(289,30),(289,167))
            poly(c,'ff785f',(298,63),(298,167),(354,167))
            poly(c,'13435e',(215,172),(367,172),(348,187),(237,187))
            for j in range(8):
                x,y=r(25,195),r(20,124)
                poly(c,'194264',(x-13,y-4),(x,y),(x+15,y-6),(x,y+5))
        if i==4:
            fade(c,(0,0,512,188),[(0,'183c6c'),(.65,'c67081'),(1,'ffb677')])
            c.paint()
            disc(c,344,98,47,'fff5bb')
            for k in range(3):
                for j in range(17):
                    x=j*34-15*k
                    y=r(58,180)+34*k
                    if j==6 and k==1:
                        y=37
                        poly(c,'1c3050',(x,41),(x+5,5),(x+10,41))
                    h=['80506b','273159','0c203e'][k]
                    poly(c,h,(x,y),(x+35,y),(x+35,300),(x,300))
                    for n in range(28):
                        if r(0,1)<.38:
                            color(c,'ffd496',r(.4,1))
                            c.rectangle(x+4+(n%4)*8,y+6+(n//4)*11,4,5)
                            c.fill()
        if i==5:
            c.scale(.4,.52)
            landscape(c)
        s.write_to_png(str(RES/(name+'.png')))


if __name__=='__main__':
    render()
