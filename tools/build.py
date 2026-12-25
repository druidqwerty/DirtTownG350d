"""Generate the entire vehicle directly in Dirt Town coordinates. No donor assets."""
from math import pi, sin, cos
import numpy as np
from geometry import Model, X, Y, Z, O, unit, basis, PAINT, GLASS
from fleet import DST, FLEET, manifest, vehicle, write_rig, write_table
import taillights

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


def running_gear(spec):
    m.offset=Y*spec.lift
    ext=spec.extension
    for s in (-1,1):
        b(ink,(s*.465,.473,-.22-ext/2),(.111,.151,3.78+ext),.013)
        b(graphite,(s*.869,.5,-.014),(.182,.064,1.615),.017)
        for i in range(3):
            b(steel,(s*(.86+.038*i),.533,-.014),(.012,.008,1.58))
    b('313b3c',(0,.41,-.16-ext/2),(1.07,.112,2.42+ext),.025)
    # The shield slopes upward; there is no horizontal front ledge under the winch.
    beam(steel,(0,.358,1.3),(0,.549,2.17),.937,.037,r=.015)
    for i in range(7):
        beam(ink,((i-3)*.115,.385,1.542),((i-3)*.115,.488,2.012),.034,.017)
    cyl(steel,(-.655,.388,-2.04-ext),Z,.048,.618)
    cyl(ink,(-.655,.388,-2.35-ext),Z,.041,.004)
    m.offset=O
    if spec.pods:
        import crawler
        crawler.add_pods(m,spec.centers)
        m.active='body'
        # The taller arches reveal the inboard suspension towers. Terminate the
        # control links inside the steering sweep, not inside the moving belt.
        for _,z in spec.axles:
            for s in (-1,1):
                pivot=np.array([s*.714,.535,z])
                beam(graphite,(s*.469,.706,z),pivot,.091,.064,side=Z,r=.01)
                for k in (-1,1):
                    beam(steel,(s*.485,.652,z+k*.354),pivot,.041,.056,side=Y,r=.009)
                cyl(graphite,(s*.71,.781,z),Y,.056,.498,14)
                cyl(steel,(s*.71,.659,z),Y,.043,.244,14)
                for i in range(7):ring('b77732',(s*.71,.693+i*.044,z),Y,.076,.012,14,5)
                b(ink,(s*.704,1.045,z),(.22,.109,.325),.024)
                cyl(steel,pivot,X,.076,.157,16,.009)
        return
    r=spec.radius
    for name,z in spec.axles:
        shaft_start=-1.425 if name=='rear' and ext else 0
        cyl(ink,(0,r,z),X,.068,spec.track-.10,14)
        cyl(graphite,(0,r,z),Z,.15,.225,16,.042)
        cyl(ink,(0,r,(z+shaft_start)/2),Z,.042,abs(z-shaft_start),12)
        for side,s in [('r',-1),('l',1)]:
            h=.724+spec.lift-r
            x=s*(spec.track/2-spec.width/2-.084)
            cyl(steel,(x,r+h/2,z),Y,.043,h,12)
            for i in range(7):
                ring('ac5924' if spec.lift>.10 else ink,(x,r+.065+i*(h-.08)/6,z),Y,.068,.012,12,5)
            pivot=spec.centers[name[0]+side]
            m.part(name[0]+side,pivot,None)
            wheel(pivot,X*s)
            # Non-uniform tyre section: scale locally about the hub and use inverse
            # transpose on normals, leaving body-mounted spares at stock dimensions.
            scale=np.array([spec.width/.293,r/.433,r/.433])
            for vertices,_ in m.draws[m.active,10]:
                vertices[:,:3]*=scale
                vertices[:,3:6]=unit(vertices[:,3:6]/scale)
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


def arch(s,z,spec):
    # Steep-sided, flat-crowned polyurethane flare, open underneath for the tyre.
    inner=[(-.538,.512),(-.491,.791),(-.454,.886),(-.391,.947),(-.288,.969),
           (.288,.969),(.391,.947),(.454,.886),(.491,.791),(.538,.512)]
    stretch=1.065 if spec.lift>.2 else 1.0
    inner=[(a*stretch,h) for a,h in inner]
    outer=[(a*1.10,h+.061*(h-.512)/.457) for a,h in inner]
    def row(profile,x):return [np.array([x*s,h,z+a]) for a,h in profile]
    lip=row(inner,.985+spec.widen); crown=row(outer,.97+spec.widen)
    inset=.448 if z>0 else .588
    wall=row(outer,.85); well=row(inner,inset)
    for i in range(len(inner)-1):
        a,h=outer[i]; a1,h1=outer[i+1]; normal=Y*(a1-a)-Z*(h1-h)
        for a,bottom,c,up in [(well,lip,ink,-normal),(lip,crown,graphite,s*X),(crown,wall,black,normal)]:
            m.face(c,[a[i],a[i+1],bottom[i+1],bottom[i]],up)
        m.face(PAINT,[wall[i],wall[i+1],(.85*s,1.264,wall[i+1][2]),(.85*s,1.264,wall[i][2])],s*X)
        m.face(ink,[well[i],well[i+1],(inset*s,.464,z)],s*X)
    tube('31383b',crown,.009,7)
    tube(ink,lip,.012,7)
    if not spec.pods and not (spec.extension and z==-1.425):
        b(ink,(s*spec.track/2,.376,z-.554*stretch),(spec.width,.288,.019))
    if spec.widen>.04:
        for vertex in crown[1:-1]:
            cyl(steel,vertex+s*.012*X,X,.009,.028,8)


def shell(spec):
    ext=spec.extension
    b(black,(0,.55,-.665-ext/2),(1.158,.255,3.013+ext),.024)
    b(black,(0,.55,1.42),(.878,.255,1.214),.024)
    b(PAINT,(0,.805,-1.71-ext/2),(1.162,.41,1.067+ext),.023)
    b(PAINT,(0,1.134,-1.71-ext/2),(1.698,.259,1.067+ext),.018)
    b(black,(0,.848,1.475),(.876,.551,1.204),.036)
    b(PAINT,(0,1.121,1.464),(1.699,.273,1.245),.023)
    b(PAINT,(0,1.993,-.826-ext/2),(1.717,.113,2.838+ext),.045)
    b(ink,(0,1.967,-.826-ext/2),(1.758,.026,2.872+ext),.011)
    b(PAINT,(0,2.037,-.815-ext/2),(1.595,.044,2.617+ext),.02)
    b(PAINT,(0,1.249,.801),(1.707,.124,.277),.025)
    for s in (-1,1):
        for _,z in spec.axles:arch(s,z,spec)
        b(PAINT,(s*.823,.886,.035),(.101,.755,1.772),.013)
        b(PAINT,(s*.825,.908,-2.142-ext),(.088,.712,.255),.016)
        b(PAINT,(s*.821,1.003,2.068),(.076,.513,.06),.012)
        b(PAINT,(s*.836,1.241,-.083-ext/2),(.074,.085,4.322+ext),.009)
        b(PAINT,(s*.819,1.934,-.832-ext/2),(.079,.075,2.794+ext),.012)
        # Two separate equipment bays behind the second row on the long wheelbase.
        b(PAINT,(s*.823,1.592,-1.667-ext/2),(.086,.687,1.167+ext),.028)
        for bay in ([0,ext] if ext else [0]):
            b(black,(s*.862,1.613,-1.651-bay),(.019,.546,.966),.008)
            b(PAINT,(s*.867,1.613,-1.651-bay),(.019,.515,.935),.008)
            if ext:
                for j in (-1,1):
                    b(graphite,(s*.885,1.847,-1.65+.32*j-bay),(.03,.025,.091),.008)
                    b(black,(s*.885,1.418,-1.65+.32*j-bay),(.026,.056,.071),.009)
                    b(zinc,(s*.903,1.417,-1.65+.32*j-bay),(.014,.012,.044))
                for j in range(4):
                    b(graphite,(s*.879,1.703-j*.038,-1.65-bay),(.02,.017,.399),.006)
        if ext:
            b(PAINT,(s*.814,.802,-1.425-ext/2),(.081,.49,.119),.012)
            b(black,(s*.878,1.613,-2.241),(.025,.65,.019),.006)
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
        b(black,(s*.877,1.088,-.075-ext/2),(.034,.053,4.299+ext),.009)
        b(steel,(s*.896,1.083,-.081-ext/2),(.006,.008,4.264+ext))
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


def front(spec):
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
    b(graphite,(0,.627,2.119),(1.872,.282,.163),.032)
    b(ink,(0,.797,2.138),(1.88,.042,.143),.009)
    # Recess under the central grille. Use the actual line exit as the only datum.
    mount=np.asarray(spec.winch)-m.offset
    beam(graphite,mount+[0,-.101,-.26],mount+[0,-.062,-.033],.696,.026,r=.009)
    for s in (-1,1):
        beam(steel,(s*.555,.473,2.052),(s*.555,.537,2.208),.303,.023,r=.009)
    b(ink,(0,.695,2.205),(.544,.173,.039),.013)
    for k in range(4):b(steel,(0,.645+.037*k,2.225),(.49,.009,.009))
    for s in (-1,1):
        b(graphite,(s*.623,.65,2.186),(.662,.30,.136),.027)
        b(black,(s*.908,.646,2.154),(.136,.318,.190),.023)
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


def rear(spec):
    # BA06: offset carrier, exposed left hinges, horizontal lights and an actual glass opening.
    b(PAINT,(0,.945,-2.21),(1.728,.815,.129),.027)
    b(PAINT,(0,1.893,-2.21),(1.715,.108,.129),.019)
    b(PAINT,(0,1.055,-2.287),(1.067,.616,.039),.014)
    b(PAINT,(0,1.887,-2.278),(1.068,.109,.038),.011)
    for s in (-1,1):
        b(PAINT,(s*.661,1.60,-2.209),(.389,.548,.128),.018)
        b(PAINT,(s*.491,1.60,-2.28),(.084,.542,.041),.012)
        b(ink,(s*.538,1.34,-2.28),(.009,1.196,.019))
    m.face(GLASS,[(-.459,1.349,-2.293),(.459,1.349,-2.293),(.459,1.847,-2.293),(-.459,1.847,-2.293)],-Z)
    surround=[]
    for cx,cy,angle in [(.409,1.791,0),(-.409,1.791,90),(-.409,1.405,180),(.409,1.405,270)]:
        for i in range(6):
            a=(angle+i*18)*pi/180
            surround.append([cx+.055*cos(a),cy+.055*sin(a),-2.301])
    tube(ink,surround+[surround[0]],.019,8)
    cyl(black,(0,1.874,-2.303),Z,.021,.064,12)
    tube(black,[(0,1.874,-2.334),(-.034,1.815,-2.337),(-.191,1.796,-2.337)],.009)
    tube(ink,[(-.389,1.787,-2.332),(.02,1.794,-2.332)],.011)
    b(black,(0,.61,-2.275),(1.864,.215,.176),.032)
    b(steel,(0,.712,-2.285),(1.82,.03,.175),.009)
    for s in (-1,1):
        b(black,(s*.899,.633,-2.264),(.148,.245,.244),.023)
        ring(steel,(s*.35,.542,-2.378),X,.049,.014,16,6)
        b(graphite,(s*.35,.55,-2.341),(.103,.083,.094),.018)
        for y in (.558,.665):cyl(steel,(s*.778,y,-2.364),Z,.013,.013,6)
    for y in (1.,1.39):
        b(khaki,(.542,y,-2.308),(.104,.055,.044),.009)
        cyl(graphite,(.545,y,-2.331),Y,.013,.092,12)
    b(ink,(-.431,1.188,-2.322),(.162,.062,.041),.014)
    b(graphite,(-.433,1.189,-2.353),(.129,.021,.027),.009)
    taillights.add_lights(m)
    b(ink,(.105,1.294,-2.358),(.521,.497,.142),.031)
    wheel((.105,1.311,-2.449),-Z,True)
    cyl(black,(.105,1.311,-2.594),Z,.175,.067,32,.015)
    star((.105,1.311,-2.64),-Z,.089)
    m.part('rear_plate',(-.334,.835,-2.319))
    plate('G 350 D',(-.334,.835,-2.319),-1,.318)
    m.active='body'
    # Drop hitch: the crossmember follows the body but the eye stays at 595 mm.
    b(black,(0,.553,-2.358),(.186,.12,.22),.017)
    b(steel,(0,.568-spec.lift/2,-2.436),(.137,.139+spec.lift,.079),.013)
    for side in (-1,1):
        beam(black,(side*.185,.572,-2.355),(side*.061,.547-spec.lift,-2.436),.04,.045,side=Y,r=.008)
    m.offset=-spec.extension*Z
    b(black,(0,.544,-2.481),(.165,.103,.14),.011)
    b(steel,(0,.592,-2.469),(.138,.155,.072),.012)
    for j in (-1,1):
        b(graphite,(0,.595+j*.068,-2.545),(.176,.024,.184),.011)
        cyl(steel,(0,.595+j*.068,-2.575),Y,.059,.026,18)
    cyl('a0a8a8',(0,.595,-2.575),Y,.021,.203,16)
    cyl('d0a050',(0,.698,-2.575),Y,.036,.019,8)


def roof(spec):
    # Slatted expedition tray with individual feet, tie-down apertures, and two straps.
    ext=spec.extension
    for s in (-1,1):
        for z in np.linspace(-1.947-ext,.365,6 if ext else 4):
            b(graphite,(s*.786,2.066,z),(.085,.112,.104),.014)
            beam(steel,(s*.855,1.973,z),(s*.78,2.116,z),.071,.024,side=Z)
            cyl(zinc,(s*.853,2.004,z),X,.009,.021,8)
        b(black,(s*.796,2.115,-.784-ext/2),(.063,.069,2.771+ext),.013)
        b(graphite,(s*.806,2.176,-.784-ext/2),(.039,.071,2.776+ext),.01)
        for z in np.linspace(-2.077-ext,.497,27 if ext else 19):
            b(ink,(s*.826,2.178,z),(.009,.032,.086),.004)
            cyl(steel,(s*.827,2.179,z+.064),X,.006,.01,8)
    for z in np.linspace(-2.107-ext,.525,21 if ext else 15):
        b(graphite,(0,2.124,z),(1.599,.046,.119),.008)
    for z in (.584,-2.15-ext):b(black,(0,2.164,z),(1.635,.089,.049),.013)
    plate('STATION WAGON 4.5',(0,2.16,.615),1,.767)
    if ext:
        for s in (-1,1):
            x=s*.36
            b('39413b',(x,2.275,-2.516),(.65,.246,1.025),.046)
            b('272e2e',(x,2.376,-2.516),(.672,.037,1.044),.015)
            for j in range(5):
                b(steel,(x,2.407,-2.904+j*.196),(.584,.019,.047),.007)
            for a in [-.292,.292]:
                b(ink,(x,2.421,-2.516+a),(.705,.015,.047))
                b(graphite,(x+.33*s,2.282,-2.516+a),(.026,.274,.047))
                b('b28c55',(x+.349*s,2.314,-2.516+a),(.015,.068,.065),.006)
    if spec.lift>.20:
        # Pair of slim recovery boards with tie-downs mounted along the rack.
        for s in (-1,1):
            b('cf6527',(s*.621,2.19,-.866),(.213,.067,1.311),.028)
            for j in range(17): b('ed8a38',(s*.621,2.229,-1.451+.073*j),(.175,.018,.023),.006)
            for z in (-1.315,-.424): b(black,(s*.621,2.243,z),(.237,.012,.054))
    wheel((0,2.291,-1.2),Y,True)
    for x in (-.228,.228):
        for z1,y1,z2,y2 in [(-1.71,2.14,-1.526,2.438),(-1.526,2.438,-.874,2.438),(-.874,2.438,-.689,2.14)]:
            beam('414936',(x,y1,z1),(x,y2,z2),.049,.012)
        b(steel,(x,2.361,-.829),(.064,.05,.04),.01)


def build():
    global m,b,cyl,ring,tube,beam
    import crawler
    for spec in FLEET:
        m=Model()
        b,cyl,ring,tube,beam=m.box,m.cylinder,m.ring,m.tube,m.beam
        running_gear(spec)
        m.offset=Y*spec.lift
        interior(); shell(spec); front(spec); roof(spec)
        m.offset=Y*spec.lift-Z*spec.extension
        rear(spec)
        m.save(DST/(spec.file+'.mesh'))
        write_table(spec.file+'.toml',vehicle(spec,taillights.lamp_points()))
        write_rig(spec)
        if spec.pods:
            base=(DST/'engine_load.luau').read_text('utf8')
            (DST/'snowcat.luau').write_bytes(crawler.render_script(spec.centers,base).encode('utf8'))
    write_table('mod.toml',manifest())

if __name__=='__main__': build()
