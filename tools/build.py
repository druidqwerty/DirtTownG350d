"""Generate the entire vehicle directly in Dirt Town coordinates. No donor assets."""
from pathlib import Path
from math import pi, sin, cos
import sys
if sys.version_info >= (3, 11):
    import tomllib
else:
    from pip._vendor import tomli as tomllib
import numpy as np
from geometry import Model, X, Y, Z, O, unit, basis, PAINT, GLASS

ROOT = Path(__file__).resolve().parents[1]
DST = ROOT/'dq_g350d_45'
m = Model()
b, cyl, ring, tube, beam = m.box, m.cylinder, m.ring, m.tube, m.beam
ink='101419'; black='1a2025'; graphite='2a3035'; steel='505b62'; zinc='9fa9ac'; alloy='c5ccca'
seat='383e3b'; tyre='191c20'; lug='202428'; khaki='535d40'; red='aa2426'; amber='f48921'


def wheel(p,axis,spare=False):
    # Tyre with recessed beads, staggered blocks, sidewall ridges and a dished eight-spoke steel rim.
    p=np.array(p); u,v,w=basis(axis)
    m.lathe(tyre,p,w,[(-.104,.222),(-.133,.254),(-.144,.322),(-.138,.38),(-.121,.411),
                       (-.08,.418),(.08,.418),(.121,.411),(.138,.38),(.144,.322),(.133,.254),(.104,.222)],48)
    for side in (1,-1):
        for r,d in ((.252,.134),(.339,.143),(.355,.142)):
            ring(lug,p+w*d*side,w,r,.0035,48,4)
    for i in range(40):
        for j in (-1,1):
            for edge in (0,1):
                a=(i+.5*(j==1)+.23*edge)*pi/20
                radial=cos(a)*u+sin(a)*v; t=np.cross(w,radial)
                k=j*(.21 if edge else -.42)
                across=w*cos(k)+t*sin(k); along=t*cos(k)-w*sin(k)
                b(lug,p+radial*(.407 if edge else .424)+j*w*(.101 if edge else .034),
                  (.074 if edge else .079,.046 if edge else .018,.042),0,(across,radial,along))
                if edge and not (i%2):
                    b(lug,p+radial*.367+j*w*.137,(.017,.043,.03),0,(w,radial,t))
    m.lathe(graphite,p,w,[(-.111,.182),(-.114,.231),(.118,.231),(.123,.223),(.119,.20),(.057,.191)],40)
    cyl(ink,p+w*.017,w,.195,.03,40)
    ring(steel,p+w*.119,w,.222,.006,40,6)
    ring(black,p+w*.108,w,.202,.009,40,5)
    cyl('34393a',p+w*.041,w,.165,.01,32)
    for i in range(8):
        a=2*pi*i/8; radial=cos(a)*u+sin(a)*v; t=np.cross(w,radial)
        beam(black,p+w*.12+radial*.048,p+w*.095+radial*.21,.042,.035,side=t,r=.004)
        beam(graphite,p+w*.115+radial*.128,p+w*.103+radial*.198+t*.044,.015,.02,side=t)
        cyl(steel,p+w*.128+radial*.059,w,.009,.022,6)
        for j in (0,1):
            cyl(zinc,p+w*.124+.211*(cos(a+j*pi/8)*u+sin(a+j*pi/8)*v),w,.004,.005,6)
    cyl(graphite,p+w*.098,w,.078,.061,16,.005)
    cyl(ink,p+w*.135,w,.042,.022,16,.004)
    if spare:
        b(black,p+w*.155,(.055,.027,.055),.006)


def running_gear():
    for s in (-1,1):
        b(ink,(s*.465,.464,0),(.111,.159,4.24),.013)
        b(graphite,(s*.869,.482,-.034),(.182,.069,1.75),.017)
        for i in range(3):
            b(steel,(s*(.86+.038*i),.517,-.034),(.012,.008,1.71))
    b('313b3c',(0,.355,0),(1.12,.123,1.84),.025)
    beam(steel,(0,.346,1.47),(0,.578,2.17),.835,.035,r=.013)
    for i in range(7):
        beam(ink,((i-3)*.096,.413,1.73),((i-3)*.096,.486,1.95),.035,.016)
    cyl(steel,(-.655,.388,-2.04),Z,.048,.618)
    cyl(ink,(-.655,.388,-2.35),Z,.041,.004)
    for name,z in [('f',1.425),('r',-1.425)]:
        m.active='body'
        cyl(ink,(0,.433,z),X,.066,1.49,14)
        cyl(graphite,(0,.433,z),Z,.152,.21,16,.045)
        cyl(ink,(0,.433,z/2),Z,.042,abs(z),12)
        for side,s in [('r',-1),('l',1)]:
            m.active='body'  # Do not parent the opposite spring to a rotating hub.
            cyl(graphite,(s*.575,.596,z),Y,.061,.325,12)
            for i in range(6):ring(ink,(s*.575,.51+i*.043,z),Y,.072,.011,10,4)
            pivot=(s*.805,.433,z)
            m.part(name+side,pivot,None); wheel(pivot,X*s)
    m.active='body'


def interior():
    m.part('cabin',O)
    b(ink,(0,.59,-.65),(1.655,.125,2.885))
    b(graphite,(0,1.164,.701),(1.617,.225,.296),.039)
    b(black,(0,1.271,.698),(1.633,.068,.326),.023)
    b(ink,(0,1.103,.445),(.392,.322,.176),.02)
    b('254356',(0,1.153,.348),(.309,.127,.018),.007)
    for x in (-.108,0,.108):cyl(steel,(x,1.013,.348),Z,.029,.023,14)
    b(black,(.434,1.295,.582),(.418,.147,.15),.026)
    for x in (.34,.528):
        cyl(ink,(x,1.292,.503),Z,.065,.018,28)
        ring(steel,(x,1.292,.492),Z,.064,.005,28,5)
        beam('e65b2a',(x,1.292,.49),(x-.029,1.32,.49),.004,.004,side=Z)
    b(black,(0,.798,-.012),(.276,.315,.948),.036)
    for i in (-1,1):
        for j in (0,1):
            b(graphite,(i*.799,.968,.263-.911*j),(.051,.556,.83),.021)
            b(black,(i*.738,1.025,.164-.911*j),(.113,.055,.404),.016)
    b(black,(0,1.854,.552),(.239,.079,.04),.015)
    b('788785',(0,1.854,.53),(.215,.059,.008))
    tube(black,[(0,1.862,.566),(0,1.919,.603)],.015)
    for i,x in enumerate([.434,-.434,.434,-.434]):
        z=.103-.895*(i//2)
        m.part(['driver_seat','passenger','seat_rl','seat_rr'][i],(x,.875,z))
        b(ink,(x,.737,z),(.402,.17,.391),.02)
        b(seat,(x,.838,z+.07),(.48,.117,.49),.045)
        beam(seat,(x,.844,z-.151),(x,1.442,z-.239),.489,.145,r=.047)
        for side in (-1,1):
            beam(graphite,(x+side*.20,.915,z-.09),(x+side*.20,1.365,z-.163),.087,.128,r=.03)
            cyl(steel,(x+.077*side,1.471,z-.241),Y,.011,.153,8)
        b(graphite,(x,1.568,z-.244),(.296,.192,.135),.041)
    hub=np.array([.434,1.244,.429]); axis=unit(Z-.415*Y)
    m.part('steering',hub)
    tube(black,[hub,hub+.175*axis],.053)
    ring(ink,hub,axis,.175,.017,36,8)
    for d in (-X,X,-np.cross(axis,X)):
        tube(graphite,[hub,hub+d*.165],.024)
    cyl(graphite,hub,axis,.063,.049,16,.009)
    m.part('steering_axis',hub+axis*.12,'steering')
    for side,s in [('l',1),('r',-1)]:
        m.part('steering_grip_'+side,hub+s*.175*X,'steering')
        p=np.array([.382+s*.076,.917,.748]); name='pedal_'+side
        m.part(name,p);pad=p-.194*Y-.084*Z
        tube(black,[p,pad],.012,8); b(ink,pad,(.092,.079,.021),.008)
        m.part(name+'_pad',pad,name);m.part(name+'_axis',p+X*.12,name)
    m.active='body'


def arch(s,z):
    # Steep-sided, flat-crowned polyurethane flare, open underneath for the tyre.
    inner=[(-.538,.512),(-.491,.791),(-.454,.886),(-.391,.947),(-.288,.969),
           (.288,.969),(.391,.947),(.454,.886),(.491,.791),(.538,.512)]
    outer=[(a*1.111,h+.061*(h-.512)/.457) for a,h in inner]
    def row(profile,x):return [np.array([x*s,h,z+a]) for a,h in profile]
    lip=row(inner,.976); crown=row(outer,.956); wall=row(outer,.85); well=row(inner,.576)
    for i in range(len(inner)-1):
        a,h=outer[i]; a1,h1=outer[i+1]; normal=Y*(a1-a)-Z*(h1-h)
        for a,bottom,c,up in [(well,lip,ink,-normal),(lip,crown,graphite,s*X),(crown,wall,black,normal)]:
            m.face(c,[a[i],a[i+1],bottom[i+1],bottom[i]],up)
        m.face(PAINT,[wall[i],wall[i+1],(.85*s,1.264,wall[i+1][2]),(.85*s,1.264,wall[i][2])],s*X)
        m.face(ink,[well[i],well[i+1],(.576*s,.464,z)],s*X)
    tube('31383b',crown,.009,7)
    tube(ink,lip,.012,7)
    b(ink,(s*.815,.376,z-.533),(.285,.288,.019))


def shell():
    # The central tunnel is deliberately lower than the seat and the rear window glass.
    b(black,(0,.55,-.072),(1.158,.255,4.201),.024)
    b(PAINT,(0,.805,-1.71),(1.162,.41,1.067),.023)
    b(PAINT,(0,1.134,-1.71),(1.698,.259,1.067),.018)
    b(black,(0,.848,1.475),(1.152,.551,1.204),.036)
    b(PAINT,(0,1.121,1.464),(1.699,.273,1.245),.023)
    b(PAINT,(0,1.993,-.826),(1.717,.113,2.838),.045)
    b(ink,(0,1.967,-.826),(1.758,.026,2.872),.011)
    b(PAINT,(0,2.037,-.815),(1.595,.044,2.617),.02)
    b(PAINT,(0,1.249,.801),(1.707,.124,.277),.025)
    for s in (-1,1):
        for z in (-1.425,1.425):arch(s,z)
        b(PAINT,(s*.823,.886,0),(.101,.755,1.668),.013)
        b(PAINT,(s*.825,.908,-2.142),(.088,.712,.255),.016)
        b(PAINT,(s*.821,.937,2.047),(.076,.637,.096),.012)
        b(PAINT,(s*.836,1.241,-.083),(.074,.085,4.322),.009)
        b(PAINT,(s*.819,1.934,-.832),(.079,.075,2.794),.012)
        # Closed cargo quarter with a recessed blank as on the exhibition truck.
        b(PAINT,(s*.823,1.592,-1.667),(.086,.687,1.167),.028)
        b(khaki,(s*.862,1.613,-1.651),(.019,.546,.966),.008)
        b(PAINT,(s*.867,1.613,-1.651),(.019,.515,.935),.008)
        b(PAINT,(s*.826,1.6,-.157),(.079,.681,.092),.008)
        b(PAINT,(s*.826,1.597,-1.064),(.084,.661,.094),.01)
        beam(PAINT,(s*.824,1.255,.828),(s*.824,1.953,.532),.093,.095,r=.018)
        for panel in [(-1.04,-.192,-.192),(-.125,.81,.55)]:
            back,fore,top=panel
            def outline(x,offset):
                return [(x*s,1.269+offset,back+offset),(x*s,1.269+offset,fore-offset),
                        (x*s,1.916-offset,top-offset),(x*s,1.916-offset,back+offset)]
            outer=outline(.857,0); inner=outline(.858,.043)
            for j in range(4):
                m.face(ink,[outer[j-1],outer[j],inner[j],inner[j-1]],s*X)
                tube(black,[inner[j-1],inner[j]],.012,8)
            m.face(GLASS,inner,s*X)
        # Four exposed hinges, rub rail, handle recesses and step on each side.
        for z in (.788,-.157,-1.114):
            base=.532 if z>-.17 else 1.03
            tube('273024',[(s*.874,base,z),(s*.874,1.257,z),(s*.86,1.931,min(z,.50))],.006,6)
        for z in (.776,-.18):
            for y in (.708,1.141):
                b(khaki,(s*.884,y,z),(.03,.048,.092),.009)
                cyl(graphite,(s*.904,y,z),Y,.011,.065,8)
        for z in (-.017,-.936):
            b(ink,(s*.878,1.135,z),(.031,.058,.164),.015)
            tube(graphite,[(s*.878,1.145,z-.073),(s*.917,1.149,z-.064),
                           (s*.917,1.149,z+.064),(s*.878,1.145,z+.073)],.012,8)
            cyl(zinc,(s*.913,1.143,z+.051),X,.008,.016,8)
        b(black,(s*.877,1.088,-.075),(.034,.053,4.299),.009)
        b(steel,(s*.896,1.083,-.081),(.006,.008,4.264))
        b(black,(s*.871,.56,-.002),(.027,.04,1.681))
        b(amber,(s*.887,1.178,1.114),(.023,.044,.072),.008)
        # Big black rectangular mirrors with an outboard steel support loop.
        tube(black,[(s*.849,1.296,.737),(s*1.067,1.327,.735),(s*1.079,1.711,.599),
                    (s*1.052,1.744,.588),(s*.842,1.744,.588)],.014,10)
        b(black,(s*1.037,1.538,.653),(.178,.29,.098),.042)
        b('81929c',(s*1.037,1.54,.601),(.147,.247,.014),.006)
    # Raked windscreen with rubber surround, true sight line through the glass and wipers.
    def windshield(x,h,offset: float=0):return np.array([x,h,.838-(h-1.277)*.424+offset])
    pane=[windshield(x,y) for x,y in [(-.806,1.278),(.806,1.278),(.806,1.934),(-.806,1.934)]]
    m.face(GLASS,pane,Z)
    for j in range(4):tube(ink,[pane[j-1],pane[j]],.024,10)
    for x in (-.395,.395):
        tube(black,[windshield(x+.245,1.288,.04),windshield(x-.023,1.379,.044)],.012,8)
        tube(ink,[windshield(x-.319,1.388,.037),windshield(x+.274,1.358,.037)],.01,8)
        cyl(steel,windshield(x+.245,1.288,.04),Z,.021,.019,10)
    # Shallow pressed hood and separate wings.
    b(ink,(0,1.257,1.46),(1.237,.045,1.317),.019)
    beam(PAINT,(0,1.314,.82),(0,1.265,2.104),1.219,.079,r=.028)
    for s in (-1,1):
        b(PAINT,(s*.736,1.246,1.477),(.265,.052,1.271),.018)
        b(ink,(s*.736,1.284,1.986),(.181,.027,.151),.012)
        b(amber,(s*.736,1.314,1.986),(.161,.048,.128),.019)
        for j in range(4):b('ffa638',(s*(.703+.022*j),1.315,2.05),(.007,.028,.004))
        cyl('474e39',(s*.398,1.342,1.031),Y,.032,.017,18)
    # Raised intake on the left with hose bands and a forward-facing rain head.
    tube(black,[(.8,1.257,1.479),(.874,1.32,1.365),(.906,1.344,1.196),(.912,1.376,.959),
                (.915,1.434,.837),(.915,1.925,.638),(.915,2.052,.621),(.915,2.103,.665),(.915,2.103,.768)],.059,18)
    for h in [1.465,1.493,1.855,1.889]:
        ring(steel,(.915,h,.837-(h-1.434)*.405),Y-.405*Z,.059,.006,18,5)
    b(graphite,(.915,2.096,.768),(.149,.134,.078),.024)
    b(ink,(.915,2.091,.807),(.12,.092,.01))
    for i in range(4):b(steel,(.915,2.058+i*.021,.817),(.125,.006,.006))


def star(p,axis,r):
    u,v,w=basis(axis); p=np.array(p)
    ring('d6dedf',p,w,r,.065*r,48,8)
    ring(steel,p-w*r*.032,w,.872*r,.023*r,40,5)
    for j in range(3):
        a=2*pi*j/3; d=v*cos(a)+u*sin(a); side=np.cross(w,d)
        tip=p+d*r*.983; mid=p+w*r*.13
        for s,col in [(-1,'e6e9e8'),(1,'9da9af')]:
            corner=p+d*r*.055+side*s*r*.154
            m.face(col,[tip,mid,corner],w)
            m.face(steel,[corner,mid,p],w)


def plate(text,p,front,width):
    # Compact metal stencil; no font or texture dependency.
    glyphs={'S':'F88F11F','T':'F444444','A':'699F999','I':'E44444E','O':'6999996',
            'N':'99DDDB9','W':'9999FF9','G':'798BB97','4':'1359F11','5':'F88E11E',
            '.':'0000004',' ':'0000000','3':'E11611E','0':'6999996','D':'E99999E'}
    step=width/(len(text)*5+3); p=np.array(p)
    b(black,p,(width,step*10,.021),.009)
    for j,letter in enumerate(text):
        for i,bits in enumerate(glyphs[letter]):
            for k in range(4):
                if int(bits,16)&(8>>k):
                    b('dce0d3',p+X*(j*5+k-len(text)*2.5+1)*step*front+Y*(3-i)*step+Z*.012*front,(step*.99,step*.99,.004))


def front():
    # Deep grille with recessed fins, screen, centre badge and separate light pods.
    b(ink,(0,1.026,2.078),(1.702,.459,.108),.037)
    b(black,(0,1.025,2.114),(1.079,.478,.059),.023)
    b('0b0f12',(0,1.026,2.149),(1.018,.412,.021),.009)
    for j in range(19):b('25292b',((j-9)*.053,1.025,2.161),(.009,.391,.012))
    for j in range(10):
        h=.847+j*.04
        b('353b40',(0,h,2.176),(1.013,.018,.038),.006)
        b('697277',(0,h+.007,2.195),(1.005,.004,.006))
    # A raised solid boss keeps the star proud of the grille, even at grazing angles.
    # The stock winch is drawn separately by Dirt Town, not stored in the DIGM.
    badge_y = 1.017  # 80 mm below revision 4; keep the bezel and star together.
    m.part('grille_badge',(0,badge_y,2.232))
    cyl(ink,(0,badge_y,2.205),Z,.121,.047,48,.006)
    star((0,badge_y,2.238),Z,.108)
    m.active='body'
    for s in (-1,1):
        x=.683*s
        b(black,(x,1.029,2.091),(.342,.439,.104),.046)
        for r,z,col in [(.145,2.134,graphite),(.136,2.144,ink),(.112,2.15,zinc),(.10,2.155,'293641'),(.075,2.159,'667c89')]:
            cyl(col,(x,1.029,z),Z,r,.013,32,.004)
        ring('d4e2e4',(x,1.029,2.167),Z,.096,.007,36,6)
        cyl('d0e3e9',(x,1.055,2.168),Z,.035,.012,24,.005)
        b('dde6de',(x,1.014,2.169),(.16,.016,.008))
        cyl(black,(x,.864,2.166),Z,.039,.059,14)
        cyl(alloy,(x,.864,2.198),Z,.027,.009,14)
    # Split bumper encloses the native winch. Its centre stays open for the game drum.
    b(graphite,(0,.627,2.092),(1.872,.282,.213),.032)
    b(ink,(0,.797,2.138),(1.88,.042,.143),.009)
    # Recess under the central grille. Use the actual line exit as the only datum.
    mount=np.array(tomllib.loads((DST/'g350d.toml').read_text('utf8'))['winch']['mount'])
    b(black,mount+[0,-.092,-.130],(.716,.047,.222),.012)
    b(ink,(0,.695,2.205),(.544,.173,.039),.013)
    for k in range(4):b(steel,(0,.645+.037*k,2.225),(.49,.009,.009))
    for s in (-1,1):
        b(graphite,(s*.623,.65,2.186),(.662,.30,.136),.027)
        b(black,(s*.908,.646,2.11),(.136,.326,.278),.023)
        b(ink,(s*.686,.654,2.254),(.303,.199,.023),.009)
        for k in range(5): b(steel,(s*.686,.569+.043*k,2.268),(.282,.01,.009))
        for x in (.379,.487,.865):
            for y in (.576,.726):cyl(steel,(s*x,y,2.257),Z,.014,.018,6)
        b(steel,(s*.309,.588,2.221),(.052,.325,.111),.014)
        ring(steel,(s*.435,.552,2.256),X,.05,.014,16,6)
        b(ink,(s*.435,.563,2.195),(.093,.092,.103),.014)
    # Side cheeks, inset line bed and guide only. The game supplies the projecting
    # gearbox, drum, moving hook and line. There must not be a second tall housing.
    m.part('fairlead',mount)
    for s in (-1,1):
        b(graphite,mount+[s*.235,.013,-.097],(.135,.189,.134),.019)
        b(black,mount+[s*.149,0,-.053],(.048,.171,.068),.014)
        cyl(zinc,mount+[s*.124,0,-.015],Y,.015,.117,14,.004)
        cyl(alloy,mount+[0,s*.047,-.032],X,.017,.267,18,.003)
        for dy in (-.06,.06):cyl(steel,mount+[s*.146,dy,-.014],Z,.011,.016,6)
    b('7a1621',mount+[0,.014,-.078],(.288,.137,.026),.009)
    for i in range(-10,11):
        tube('c32735',[mount+[i*.012,-.04,-.063],mount+[i*.012,.079,-.06]],.006,6)
    m.active='body'
    # Remote cradle sits on the driver's front wing.
    b(black,(.869,1.151,1.245),(.035,.171,.112),.009)
    b(steel,(.89,1.084,1.245),(.04,.025,.124))


def rear():
    b(PAINT,(0,1.24,-2.21),(1.728,1.413,.129),.027)
    b(ink,(0,1.246,-2.275),(1.365,1.391,.022),.01)
    b(PAINT,(0,1.255,-2.29),(1.34,1.334,.031),.013)
    b('36423a',(0,1.621,-2.305),(1.179,.508,.015),.007)
    b(khaki,(0,1.621,-2.315),(1.142,.468,.014),.006)
    b(black,(0,.61,-2.275),(1.864,.215,.176),.032)
    b(steel,(0,.712,-2.285),(1.82,.03,.175),.009)
    for s in (-1,1):
        x=s*.755
        b(ink,(x,.856,-2.292),(.223,.241,.041),.019)
        for h,col in [(.919,amber),(.852,'c62423'),(.785,'9c1b1f')]:
            b(col,(x,h,-2.317),(.202,.061,.022),.01)
            for k in range(5):b(col,(x+.037*(k-2),h,-2.33),(.012,.054,.006))
        b('e6dcbe',(x+s*.048,.784,-2.336),(.07,.047,.01))
        b(black,(s*.899,.633,-2.264),(.148,.245,.244),.023)
        ring(steel,(s*.48,.542,-2.378),X,.049,.014,16,6)
        b(graphite,(s*.48,.55,-2.341),(.103,.083,.094),.018)
        for y in (.98,1.66):
            b(black,(s*.666,y,-2.309),(.115,.054,.032),.01)
    b(black,(.545,1.143,-2.328),(.069,.207,.041),.014)
    b(ink,(0,1.294,-2.358),(.521,.497,.142),.031)
    wheel((0,1.311,-2.434),-Z,True)
    cyl(black,(0,1.311,-2.579),Z,.175,.067,32,.015)
    star((0,1.311,-2.625),-Z,.089)
    m.part('rear_plate',(.65,.621,-2.381))
    plate('G 350 D',(.65,.621,-2.381),-1,.332)
    m.active='body'
    # Clevis: apex of the two plates is exactly the native hitch.at point.
    b(black,(0,.544,-2.376),(.193,.126,.371),.014)
    b(steel,(0,.592,-2.469),(.138,.155,.072),.012)
    for j in (-1,1):
        b(graphite,(0,.595+j*.068,-2.545),(.176,.024,.184),.011)
        cyl(steel,(0,.595+j*.068,-2.575),Y,.059,.026,18)
    cyl('a0a8a8',(0,.595,-2.575),Y,.021,.203,16)
    cyl('d0a050',(0,.698,-2.575),Y,.036,.019,8)


def roof():
    # Slatted expedition tray with individual feet, tie-down apertures, and two straps.
    for s in (-1,1):
        for z in (-1.947,-1.201,-.43,.365):
            b(graphite,(s*.786,2.066,z),(.085,.112,.104),.014)
            beam(steel,(s*.855,1.973,z),(s*.78,2.116,z),.071,.024,side=Z)
            cyl(zinc,(s*.853,2.004,z),X,.009,.021,8)
        b(black,(s*.796,2.115,-.784),(.063,.069,2.771),.013)
        b(graphite,(s*.806,2.176,-.784),(.039,.071,2.776),.01)
        for j in range(19):
            b(ink,(s*.826,2.178,-2.077+.143*j),(.009,.032,.086),.004)
            cyl(steel,(s*.827,2.179,-2.013+.143*j),X,.006,.01,8)
    for i in range(15):
        b(graphite,(0,2.124,-2.107+.188*i),(1.599,.046,.119),.008)
    for z in (.584,-2.15):b(black,(0,2.164,z),(1.635,.089,.049),.013)
    plate('STATION WAGON 4.5',(0,2.16,.615),1,.767)
    wheel((0,2.291,-1.2),Y,True)
    for x in (-.228,.228):
        for z1,y1,z2,y2 in [(-1.71,2.14,-1.526,2.438),(-1.526,2.438,-.874,2.438),(-.874,2.438,-.689,2.14)]:
            beam('414936',(x,y1,z1),(x,y2,z2),.049,.012)
        b(steel,(x,2.361,-.829),(.064,.05,.04),.01)


def build():
    running_gear(); interior(); shell(); front(); rear(); roof()
    m.save(DST/'g350d.mesh')

if __name__=='__main__': build()
