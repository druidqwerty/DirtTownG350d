"""Generate the entire vehicle directly in Dirt Town coordinates. No donor assets."""
from math import pi, sin, cos
import numpy as np
from geometry import (
    Model, X, Y, Z, O, unit, basis,
    PAINT, FENDERS, BUMPERS, RACK, RIMS, GLASS, LAMP, BEACON,
)
from fleet import DST, FLEET, manifest, vehicle, write_rig, write_table
from field_display import add_field_display
import audio_synth
import coarsegen
import crane_kit
import interior as interior_mod
import plow_kit
import taillights
import tipper_kit
import trailer_kit
import walkgen

m = Model()
b, cyl, ring, tube, beam = m.box, m.cylinder, m.ring, m.tube, m.beam
ink='101419'; black='1a2025'; graphite='2a3035'; steel='505b62'; zinc='9fa9ac'; alloy='c5ccca'
tyre='191c20'; lug='202428'; khaki='535d40'; red='aa2426'; amber='f48921'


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
    m.lathe(RIMS,p,w,[(-.111,.182),(-.114,.231),(.118,.231),(.123,.223),(.119,.20),(.057,.191)],40)
    cyl(ink,p+w*.017,w,.195,.03,40)
    ring(RIMS,p+w*.119,w,.222,.006,40,6)
    ring(black,p+w*.108,w,.202,.009,40,5)
    cyl('34393a',p+w*.041,w,.165,.01,32)
    for i in range(8):
        a=2*pi*i/8; radial=cos(a)*u+sin(a)*v; t=np.cross(w,radial)
        beam(RIMS,p+w*.12+radial*.048,p+w*.095+radial*.21,.042,.035,side=t,r=.004)
        beam(graphite,p+w*.115+radial*.128,p+w*.103+radial*.198+t*.044,.015,.02,side=t)
        cyl(steel,p+w*.128+radial*.059,w,.009,.022,6)
        for j in (0,1):
            cyl(zinc,p+w*.124+.211*(cos(a+j*pi/8)*u+sin(a+j*pi/8)*v),w,.004,.005,6)
    cyl(RIMS,p+w*.098,w,.078,.061,16,.005)
    cyl(ink,p+w*.135,w,.042,.022,16,.004)
    if spare:
        b(black,p+w*.155,(.055,.027,.055),.006)


def _tow_ring(name, piv, face_sign):
    """Articulated steel recovery U-shackle matching [rings] + [[recovery]]."""
    rpiv = np.asarray(piv, dtype=float)
    m.part(name, rpiv, 'body')
    cyl(zinc, rpiv, X, 0.013, 0.072, 12, 0.003)
    bow = [
        rpiv + np.array([0.028, 0.0, 0.0]),
        rpiv + np.array([0.034, -0.048, 0.0]),
        rpiv + np.array([0.024, -0.082, 0.0]),
        rpiv + np.array([0.0, -0.095, 0.0]),
        rpiv + np.array([-0.024, -0.082, 0.0]),
        rpiv + np.array([-0.034, -0.048, 0.0]),
        rpiv + np.array([-0.028, 0.0, 0.0]),
    ]
    tube(steel, bow, 0.012, 10)
    m.part(name + '_tip', rpiv - 0.095 * Y, name)
    m.part(name + '_hinge', rpiv + 0.10 * X, name)
    # _face points INTO the bumper (-Z on front bumper, +Z on rear bumper) per Dirt Town [rings].
    m.part(name + '_face', rpiv - 0.10 * face_sign * Z, name)
    m.active = 'body'


def running_gear(spec):
    m.offset=Y*spec.lift
    ext=spec.extension
    cab_only=bool(getattr(spec, 'crane', False) or getattr(spec, 'tipper', False))
    for s in (-1,1):
        b(ink,(s*.465,.473,-.22-ext/2),(.111,.151,3.78+ext),.013)
        if cab_only:
            # 2-door cab step stops cleanly ahead of crane outriggers / tipper sub-frame.
            b(graphite,(s*.869,.5,.29),(.182,.064,1.02),.017)
            for i in range(3):
                b(steel,(s*(.86+.038*i),.533,.29),(.012,.008,.98))
        else:
            b(graphite,(s*.869,.5,-.014),(.182,.064,1.615),.017)
            for i in range(3):
                b(steel,(s*(.86+.038*i),.533,-.014),(.012,.008,1.58))
    b('313b3c',(0,.41,-.16-ext/2),(1.07,.112,2.42+ext),.025)
    # The shield slopes upward; there is no horizontal front ledge under the winch.
    beam(steel,(0,.358,1.3),(0,.549,2.17),.937,.037,r=.015)
    for i in range(7):
        beam(ink,((i-3)*.115,.385,1.542),((i-3)*.115,.488,2.012),.034,.017)
    tube(steel,[(-.52,.388,-1.76-ext),(-.52,.388,-1.96-ext),(-.655,.388,-2.12-ext),(-.655,.388,-2.35-ext)],.046,16)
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
    dy=spec.lift
    for name,z in spec.axles:
        # Live articulating solid axle root part driven by [[rigid_axle]] in rig TOML.
        axle_part='axle_'+name[0]
        m.part(axle_part,(0,r,z),None)
        cyl(ink,(0,r,z),X,.068,spec.track-.10,14)
        cyl(graphite,(0,r,z),Z,.15,.225,16,.042)
        cyl(steel,(0,r,z-.105 if name=='front' else z+.105),Z,.108,.030,14,.005)
        for s in (-1,1):
            x_perch=s*(spec.track/2-spec.width/2-.084)
            cyl(graphite,(x_perch,r+.058,z),Y,.072,.024,12,.004)
            cyl(steel,(s*(spec.track/2-.12),r,z),X,.145,.040,16,.005)
        m.active='body'
        # Exposed solid-axle linkages on lifted / 6x6 variants: Panhard bar, radius arms & steering tie-rod.
        if spec.lift > .10:
            pan_x = spec.track/2 - spec.width/2 - .14
            pan_z = z - .095 if name == 'front' else z + .095
            s_pan = 1 if name == 'front' else -1
            p_axle = np.array([s_pan * pan_x, r + .055, pan_z])
            p_frame = np.array([-s_pan * .44, .47 + spec.lift, pan_z])
            tube(steel, [p_axle, p_frame], .019, 10)
            for ep in (p_axle, p_frame):
                cyl(ink, ep, Z, .030, .042, 10, .004)
            # Twin forged longitudinal radius arms to ladder frame brackets.
            arm_dz = -.60 if name == 'front' else .54
            for s in (-1, 1):
                a_end = np.array([s * .49, r - .015, z])
                f_end = np.array([s * .465, .435 + spec.lift, z + arm_dz])
                beam(graphite, a_end, f_end, .042, .052, side=X, r=.007)
                cyl(ink, f_end, X, .032, .058, 10, .004)
            if name == 'front':
                # Heavy-duty steering tie-rod behind front axle + damper + drag link.
                tie_len = spec.track - spec.width - .12
                cyl(steel, (0, r - .025, z - .115), X, .018, tie_len, 12, .003)
                cyl('ac5924', (.12, r + .018, z - .145), X, .024, .34, 12, .004)
                cyl(alloy, (-.12, r + .018, z - .145), X, .012, .24, 10)
                tube(steel, [(-pan_x, r + .015, z + .085), (.42, .51 + spec.lift, z + .115)], .017, 10)
        for side,s in [('r',-1),('l',1)]:
            h=.724+spec.lift-r
            x=s*(spec.track/2-spec.width/2-.084)
            cyl(steel,(x,r+h/2,z),Y,.043,h,12)
            for i in range(7):
                ring('ac5924' if spec.lift>.10 else ink,(x,r+.065+i*(h-.08)/6,z),Y,.068,.012,12,5)
            pivot=spec.centers[name[0]+side]
            m.part(name[0]+side,pivot,None)
            wheel(pivot,X*s)
            # Non-uniform tyre section: scale both painted rim and slot-10 tyre about the hub.
            scale=np.array([spec.width/.293,r/.433,r/.433])
            m.scale_part(m.active, scale)
            m.active='body'

    # Live spinning steel propeller shafts driven by [[driveshaft]] in rig TOML (drawn along local +Z).
    def add_shaft(sname, parent_a, p_a, parent_b, p_b, len_tube, len_slip):
        pa = np.asarray(p_a, dtype=float)
        pb = np.asarray(p_b, dtype=float)
        m.part(sname, pa, parent_a)
        cyl(steel, pa + Z * (len_tube * 0.5), Z, 0.036, len_tube, 12, 0.004)
        cyl(ink, pa + Z * 0.025, Z, 0.052, 0.050, 12, 0.005)
        m.part(sname + '_pin', pb, parent_b)
        cyl(graphite, pb + Z * (len_slip * 0.5), Z, 0.028, len_slip, 12, 0.003)
        cyl(ink, pb + Z * 0.025, Z, 0.048, 0.046, 12, 0.004)
        m.part(sname + '_in', pa, parent_a)
        cyl(graphite, pa - Z * 0.015, Z, 0.060, 0.038, 12, 0.005)
        m.part(sname + '_out', pb, parent_b)
        cyl(graphite, pb - Z * 0.015, Z, 0.060, 0.038, 12, 0.005)
        m.active = 'body'

    add_shaft('shaft_f', 'body', (0.0, 0.44 + dy, 0.08), 'axle_f', (0.0, r + 0.02, 1.35), 0.82, 0.56)
    rear_first_axle = 'axle_m' if ext else 'axle_r'
    add_shaft('shaft_r', 'body', (0.0, 0.44 + dy, -0.18), rear_first_axle, (0.0, r + 0.02, -1.285), 0.70, 0.50)
    if ext:
        add_shaft('shaft_inter', 'axle_m', (0.0, r + 0.02, -1.565), 'axle_r', (0.0, r + 0.02, -1.425 - ext + 0.14), 0.58, 0.42)
        # Live tandem walking balance beams driven by [[beam]] in rig TOML.
        z_mid = -1.425 - ext * 0.5
        for side, s in (('r', -1.0), ('l', 1.0)):
            bpiv = np.array([s * 0.465, r + 0.02, z_mid])
            m.part('bogie_' + side, bpiv, None)
            b(graphite, bpiv, (0.068, 0.095, ext + 0.08), 0.012)
            cyl(steel, bpiv, X, 0.062, 0.105, 14, 0.006)
            cyl('b77732', bpiv, X, 0.036, 0.120, 12, 0.004)
            for dz_end in (-ext * 0.5, ext * 0.5):
                cyl(ink, bpiv + Z * dz_end, X, 0.045, 0.095, 12, 0.004)
            m.active = 'body'


def arch(s,z,spec):
    # Steep-sided, flat-crowned polyurethane flare (FENDERS paint zone), open underneath for the tyre.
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
        for a,bottom,c,up in [(well,lip,ink,-normal),(lip,crown,FENDERS,s*X),(crown,wall,FENDERS,normal)]:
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
    cab_only=bool(getattr(spec, 'crane', False) or getattr(spec, 'tipper', False))
    # Underbody floor pan: lower front bay floor so OM 656 oil pan clears cleanly above Y = 0.65.
    b(black,(0,.535,1.42),(.878,.220,1.214),.022)
    if cab_only:
        # 2-door chassis-cab underbody floor pan stops at rear cab bulkhead (Z = -0.25).
        b(black,(0,.55,.29),(1.158,.255,1.12),.024)
    else:
        b(black,(0,.55,-.665-ext/2),(1.158,.255,3.013+ext),.024)
        b(PAINT,(0,.805,-1.71-ext/2),(1.162,.41,1.067+ext),.023)
        b(PAINT,(0,1.134,-1.71-ext/2),(1.698,.259,1.067+ext),.018)
        b(PAINT,(0,1.993,-.826-ext/2),(1.717,.113,2.838+ext),.045)
        b(ink,(0,1.967,-.826-ext/2),(1.758,.026,2.872+ext),.011)
        b(PAINT,(0,2.037,-.815-ext/2),(1.595,.044,2.617+ext),.02)
    # Cowl plenum between windscreen base and rear hood hinge edge.
    b(PAINT,(0,1.249,.801),(1.707,.124,.277),.025)

    for s in (-1,1):
        # Wheel arches: front only on 2-door chassis-cabs (tandem mudguards live on crane_kit/tipper_kit).
        for _,z in (spec.axles[:1] if cab_only else spec.axles):
            arch(s,z,spec)
        # Front wing outer side boxes flanking the open OM 656 engine bay (|X| = 0.595..0.855).
        b(PAINT,(s*.725,1.121,1.464),(.260,.273,1.245),.020)
        b(PAINT,(s*.821,1.003,2.068),(.076,.513,.06),.012)
        # Front A-pillar lower jamb + rocker sill beneath openable front door (Z = -0.16..+0.92).
        b(PAINT,(s*.823,.886,.850),(.101,.755,.142),.013)
        b(PAINT,(s*.823,.538,.310),(.101,.064,1.00),.012)
        # B-pillar full-height post behind front door (Z = -0.157).
        b(PAINT,(s*.826,1.235,-.157),(.082,1.41,.092),.008)
        # Raked A-pillar windscreen post.
        beam(PAINT,(s*.824,1.255,.828),(s*.824,1.953,.532),.093,.095,r=.018)
        # Front wing beltline & rub-rail segments (door_fl/fr carry their own matching strips).
        b(PAINT,(s*.836,1.241,1.430),(.074,.085,1.300),.009)
        b(black,(s*.877,1.088,1.430),(.034,.053,1.300),.009)
        b(steel,(s*.896,1.083,1.430),(.006,.008,1.280))
        b(black,(s*.871,.56,.310 if cab_only else -.002),(.027,.04,1.08 if cab_only else 1.681))
        b((BEACON, amber),(s*.887,1.178,1.114),(.023,.044,.072),.008)

        if cab_only:
            # 2-door cab cant rail sealing top of door_fl / door_fr up to cab roof.
            b(PAINT,(s*.819,1.934,.17),(.079,.075,.80),.012)
        else:
            # Rear door lower side skin ahead of rear wheel arch (Z = -0.851..-0.159), rear corner, C-pillar, cant rail & bays.
            b(PAINT,(s*.823,.886,-.505),(.101,.755,.692),.013)
            b(PAINT,(s*.825,.908,-2.142-ext),(.088,.712,.255),.016)
            b(PAINT,(s*.836,1.241,-1.198-ext/2),(.074,.085,2.088+ext),.009)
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
            b(PAINT,(s*.826,1.597,-1.064),(.084,.661,.094),.01)
            # Rear side passenger window only (front window is mounted on articulating door_fl/fr).
            back,fore,top = -1.04,-.192,-.192
            def outline(x,offset):
                return [(x*s,1.269+offset,back+offset),(x*s,1.269+offset,fore-offset),
                        (x*s,1.916-offset,top-offset),(x*s,1.916-offset,back+offset)]
            outer=outline(.857,0); inner=outline(.858,.043)
            for j in range(4):
                m.face(ink,[outer[j-1],outer[j],inner[j],inner[j-1]],s*X)
                tube(black,[inner[j-1],inner[j]],.012,8)
            m.face(GLASS,inner,s*X)
            # Rear door panel shut line, exposed B-pillar hinges, handle & rear rub-rail.
            for z in (-.157,-1.114):
                base=.532 if z>-.17 else 1.03
                tube('273024',[(s*.874,base,z),(s*.874,1.257,z),(s*.86,1.931,min(z,.50))],.006,6)
            for y in (.708,1.141):
                b(khaki,(s*.884,y,-.18),(.03,.048,.092),.009)
                cyl(graphite,(s*.904,y,-.18),Y,.011,.065,8)
            z=-.936
            b(ink,(s*.878,1.135,z),(.031,.058,.164),.015)
            tube(graphite,[(s*.878,1.145,z-.073),(s*.917,1.149,z-.064),
                           (s*.917,1.149,z+.064),(s*.878,1.145,z+.073)],.012,8)
            cyl(zinc,(s*.913,1.143,z+.051),X,.008,.016,8)
            b(black,(s*.877,1.088,-1.195-ext/2),(.034,.053,2.065+ext),.009)
            b(steel,(s*.896,1.083,-1.195-ext/2),(.006,.008,2.040+ext))

    # Raked windscreen with rubber surround, true sight line through glass, and articulated wipers.
    def windshield(x,h,offset: float=0):return np.array([x,h,.838-(h-1.277)*.424+offset])
    pane=[windshield(x,y) for x,y in [(-.806,1.278),(.806,1.278),(.806,1.934),(-.806,1.934)]]
    m.face(GLASS,pane,Z)
    for j in range(4):tube(ink,[pane[j-1],pane[j]],.024,10)

    # Articulated [wipers]: wiper_l and wiper_r sweeping upward (+Y) tangent to windshield plane.
    wiper_axis = -0.10 * unit(0.424 * Y + Z)
    for wname, wx in (('wiper_r', -0.395), ('wiper_l', 0.395)):
        wpiv = windshield(wx + 0.245, 1.288, 0.040)
        m.part(wname, wpiv, 'body')
        m.part(wname + '_axis', wpiv + wiper_axis, wname)
        m.active = wname
        cyl(steel, wpiv, unit(0.424 * Y + Z), 0.020, 0.018, 10)
        tube(black, [wpiv, windshield(wx - 0.023, 1.379, 0.044)], 0.011, 8)
        tube(ink, [windshield(wx - 0.319, 1.388, 0.037), windshield(wx + 0.274, 1.358, 0.037)], 0.010, 8)
    m.active = 'body'

    # Front wings + iconic W464 wing-top amber turn pods (BEACON slot 7) + slim louvered brush-guard cages.
    for s in (-1,1):
        b(PAINT,(s*.736,1.246,1.477),(.265,.052,1.271),.018)
        b(ink,(s*.736,1.284,1.986),(.181,.027,.151),.012)
        b((BEACON, amber),(s*.736,1.314,1.986),(.161,.048,.128),.019)
        for j in range(4):
            b((BEACON, 'ffa638'),(s*(.703+.022*j),1.315,2.05),(.007,.028,.004))
        # Open steel tubular stone-guard cage over & behind each wing turn pod (authentic W464 expedition trim).
        for gx in (s * .642, s * .830):
            tube(graphite, [(gx, 1.276, 1.895), (gx, 1.358, 1.915), (gx, 1.366, 2.065), (gx, 1.280, 2.075)], .008, 8)
            cyl(steel, (gx, 1.274, 1.895), Y, .012, .008, 8)
            cyl(steel, (gx, 1.274, 2.075), Y, .012, .008, 8)
        for gz, gy in ((1.915, 1.358), (1.990, 1.364), (2.065, 1.366)):
            tube(black, [(s * .642, gy, gz), (s * .830, gy, gz)], .007, 8)

    # Raised intake snorkel on the left with hose bands and forward-facing rain head (matches [[engine]] flood).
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
    # Deep grille with recessed fins, screen, centre badge and emissive LED light pods (LAMP slot 6).
    b(ink,(0,1.026,2.078),(1.702,.459,.108),.037)
    b(black,(0,1.025,2.114),(1.079,.478,.059),.023)
    b('0b0f12',(0,1.026,2.149),(1.018,.412,.021),.009)
    for j in range(19):b('25292b',((j-9)*.053,1.025,2.161),(.009,.391,.012))
    for j in range(10):
        h=.847+j*.04
        b('353b40',(0,h,2.176),(1.013,.018,.038),.006)
        b('697277',(0,h+.007,2.195),(1.005,.004,.006))
    # A raised solid boss keeps the star proud of the grille, even at grazing angles.
    badge_y = 1.017
    m.part('grille_badge',(0,badge_y,2.232))
    cyl(ink,(0,badge_y,2.205),Z,.121,.047,48,.006)
    star((0,badge_y,2.238),Z,.108)
    m.active='body'
    for s in (-1,1):
        x=.683*s
        b(black,(x,1.029,2.091),(.342,.439,.104),.046)
        for r,z,col in [(.145,2.134,graphite),(.136,2.144,ink),(.112,2.15,zinc),(.10,2.155,(LAMP,'b8d8e6')),(.075,2.159,(LAMP,'dff2fa'))]:
            cyl(col,(x,1.029,z),Z,r,.013,32,.004)
        ring((LAMP,'e4f2f4'),(x,1.029,2.167),Z,.096,.007,36,6)
        cyl((LAMP,'e0f3f9'),(x,1.055,2.168),Z,.035,.012,24,.005)
        b((LAMP,'edf6ee'),(x,1.014,2.169),(.16,.016,.008))
        cyl(black,(x,.864,2.166),Z,.039,.059,14)
        cyl((LAMP,'e6eff2'),(x,.864,2.198),Z,.027,.009,14)
    # Split steel bumper (BUMPERS paint zone) encloses the native winch.
    b(BUMPERS,(0,.627,2.119),(1.872,.282,.163),.032)
    b(ink,(0,.797,2.138),(1.88,.042,.143),.009)
    mount=np.asarray(spec.winch)-m.offset
    beam(BUMPERS,mount+[0,-.101,-.26],mount+[0,-.062,-.033],.696,.026,r=.009)
    for s in (-1,1):
        beam(steel,(s*.555,.473,2.052),(s*.555,.537,2.208),.303,.023,r=.009)
    b(ink,(0,.695,2.205),(.544,.173,.039),.013)
    for k in range(4):b(steel,(0,.645+.037*k,2.225),(.49,.009,.009))
    for s in (-1,1):
        b(BUMPERS,(s*.623,.65,2.186),(.662,.30,.136),.027)
        b(BUMPERS,(s*.908,.646,2.154),(.136,.318,.190),.023)
        b(ink,(s*.686,.654,2.254),(.303,.199,.023),.009)
        for k in range(5): b(steel,(s*.686,.569+.043*k,2.268),(.282,.01,.009))
        for x in (.379,.487,.865):
            for y in (.576,.726):cyl(steel,(s*x,y,2.257),Z,.014,.018,6)
        b(steel,(s*.309,.588,2.221),(.052,.325,.111),.014)
        b(ink,(s*.435,.563,2.195),(.093,.092,.103),.014)
        _tow_ring('tow_ring_front_l' if s == 1 else 'tow_ring_front_r', (s*.435,.552,2.256), 1)
    # Fairlead side cheeks and roller bed only; Dirt Town owns the winch drum, hook & rope.
    # Utility Plow replaces the front winch bay with a heavy DIN hydraulic plow mounting plate.
    if not getattr(spec, 'plow', False):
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
    # Stationary rear body frame around the openable door_rear aperture (X = -0.535..+0.535, Y = 0.75..1.88).
    b(PAINT,(0,.645,-2.21),(1.728,.215,.129),.020)
    b(PAINT,(0,1.893,-2.21),(1.715,.108,.129),.019)
    for s in (-1,1):
        # Lower rear corner quarter panels flanking the openable rear door sill.
        b(PAINT,(s*.700,1.010,-2.21),(.328,.690,.129),.020)
        # Upper D-pillar corner posts flanking the rear door opening.
        b(PAINT,(s*.695,1.600,-2.209),(.328,.548,.128),.018)
    # Rear steel bumper (BUMPERS paint zone) + step plate + swinging recovery tow rings.
    b(BUMPERS,(0,.61,-2.275),(1.864,.215,.176),.032)
    b(steel,(0,.712,-2.285),(1.82,.03,.175),.009)
    for s in (-1,1):
        b(BUMPERS,(s*.899,.633,-2.264),(.148,.245,.244),.023)
        b(graphite,(s*.35,.55,-2.341),(.103,.083,.094),.018)
        _tow_ring('tow_ring_back_l' if s == 1 else 'tow_ring_back_r', (s*.35,.542,-2.378), -1)
        for y in (.558,.665):cyl(steel,(s*.778,y,-2.364),Z,.013,.013,6)
    taillights.add_lights(m)
    # Expedition 6x6 roof-access rear ladder on right D-pillar (clears left-hinged door_rear, spare & taillight).
    if spec.extension > 0:
        for rx in (-.80, -.58):
            tube(RACK, [(rx, .96, -2.31), (rx, 2.04, -2.31), (rx, 2.13, -2.18)], .014, 10)
            b(steel, (rx, .97, -2.275), (.038, .048, .055), .005)
            b(steel, (rx, 1.92, -2.275), (.038, .048, .055), .005)
        for ry in np.linspace(1.06, 1.96, 5):
            cyl(RACK, (-.69, float(ry), -2.31), X, .012, .22, 10)
            b(steel, (-.69, float(ry) + .011, -2.31), (.18, .004, .014))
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
    # Slatted expedition tray (RACK paint zone) with feet, work lamps, roof beacon & cargo gear.
    ext=spec.extension
    for s in (-1,1):
        for z in np.linspace(-1.947-ext,.365,6 if ext else 4):
            b(RACK,(s*.786,2.066,z),(.085,.112,.104),.014)
            beam(steel,(s*.855,1.973,z),(s*.78,2.116,z),.071,.024,side=Z)
            cyl(zinc,(s*.853,2.004,z),X,.009,.021,8)
        b(RACK,(s*.796,2.115,-.784-ext/2),(.063,.069,2.771+ext),.013)
        b(RACK,(s*.806,2.176,-.784-ext/2),(.039,.071,2.776+ext),.01)
        for z in np.linspace(-2.077-ext,.497,27 if ext else 19):
            b(ink,(s*.826,2.178,z),(.009,.032,.086),.004)
            cyl(steel,(s*.827,2.179,z+.064),X,.006,.01,8)
    for z in np.linspace(-2.107-ext,.525,21 if ext else 15):
        b(RACK,(0,2.124,z),(1.599,.046,.119),.008)
    for z in (.584,-2.15-ext):b(RACK,(0,2.164,z),(1.635,.089,.049),.013)
    plate('STATION WAGON 4.5',(0,2.16,.615),1,.767)
    # Pair of forward LED expedition roof work lamps (LAMP slot 6) flanking the front rack plate.
    for s in (-1,1):
        b(black,(s*.56,2.172,.590),(.26,.058,.058),.010)
        b((LAMP,'f5f8ff'),(s*.56,2.172,.621),(.22,.038,.010),.003)
    # Roof amber warning beacon (BEACON slot 7) aligned with [warning_light] at [0.0, 2.25 + dy, 0.36].
    bx,by,bz = 0.0, 2.25, 0.36
    b(RACK,(bx,2.148,bz),(.22,.024,.20),.006)
    cyl(black,(bx,2.182,bz),Y,.078,.048,24,.006)
    cyl(steel,(bx,2.208,bz),Y,.072,.014,24,.003)
    cyl(BEACON,(bx,by,bz),Y,.066,.086,28,.018)
    cyl(ink,(bx,by+.045,bz),Y,.052,.010,20,.003)
    ring(steel,(bx,by+.010,bz),Y,.074,.004,24,6)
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


def sync_panels():
    """Dirt Town loads one self-contained step script per machine."""
    start, end = '-- BEGIN shared access panels', '-- END shared access panels'
    source = (DST / 'doors_step.luau').read_text('utf8')
    block = source[source.index(start):source.index(end) + len(end)]
    for name in ('crane_step.luau', 'plow_step.luau'):
        path = DST / name
        script = path.read_text('utf8')
        first, last = script.index(start), script.index(end) + len(end)
        assert first < last and script.count(start) == script.count(end) == 1
        if script[first:last] != block:
            path.write_bytes((script[:first] + block + script[last:]).encode('utf8'))


def build():
    global m,b,cyl,ring,tube,beam
    import crawler
    sync_panels()
    audio_synth.generate_audio(DST)
    for spec in FLEET:
        m=Model()
        b,cyl,ring,tube,beam=m.box,m.cylinder,m.ring,m.tube,m.beam
        if spec.trailer:
            trailer_kit.build_trailer_model(m, spec, wheel)
        else:
            running_gear(spec)
            m.offset=Y*spec.lift
            interior_mod.add_interior(m, spec)
            interior_mod.add_engine_bay(m, spec)
            interior_mod.add_opening_panels(m, spec, wheel, plate, star)
            shell(spec)
            front(spec)
            if spec.crane:
                m.offset=O
                crane_kit.add_crane_superstructure(m, spec)
            elif spec.tipper:
                m.offset=O
                tipper_kit.add_tipper_superstructure(m, spec)
            else:
                roof(spec)
                m.offset=Y*spec.lift-Z*spec.extension
                rear(spec)
                if spec.plow:
                    m.offset=O
                    plow_kit.add_plow_assembly(m, spec)
            # Append after all original assemblies to preserve existing DIGM
            # node and primitive indices (including articulated equipment).
            m.offset = Y * spec.lift
            add_field_display(m)
        mesh_path=DST/(spec.file+'.mesh')
        m.save(mesh_path)
        walkgen.write_walk(mesh_path, DST/(spec.file+'.walk.toml'), spec)
        coarsegen.write_coarse(mesh_path, DST/(spec.file+'.coarse'))
        write_table(spec.file+'.toml',vehicle(spec,taillights.lamp_points()))
        write_rig(spec)
        if spec.pods:
            base=(DST/'engine_load.luau').read_text('utf8')
            (DST/'snowcat.luau').write_bytes(crawler.render_script(spec.centers,base).encode('utf8'))
    write_table('mod.toml',manifest())

if __name__=='__main__': build()
