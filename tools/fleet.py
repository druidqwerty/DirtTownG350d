"""One set of hard points feeds the models, rigs, vehicle tables and QA."""
from dataclasses import dataclass
import json
from math import pi
from pathlib import Path
import sys
if sys.version_info >= (3, 11):
    import tomllib
else:
    from pip._vendor import tomli as tomllib

ROOT = Path(__file__).resolve().parents[1]
DST = ROOT / 'dq_g350d_45'
TEMPLATE = Path(__file__).with_name('vehicle_template.toml')
VERSION = '1.4.0'
REVISION = 11


@dataclass(frozen=True)
class Spec:
    file: str
    id: str
    label: str
    paint: tuple[float, float, float]
    lift: float
    radius: float
    width: float
    track: float
    pressure: int
    mass: int
    diff: float
    first: float
    top_speed: float
    steer: int
    travel: float
    spring: float
    extension: float = 0.0
    pods: bool = False
    keyed: float = 0.18
    crane: bool = False
    tipper: bool = False
    plow: bool = False
    trailer: bool = False
    fenders: tuple[float, float, float] = (0.135, 0.150, 0.165)
    bumpers: tuple[float, float, float] = (0.155, 0.175, 0.195)
    rack: tuple[float, float, float] = (0.130, 0.150, 0.165)
    rims: tuple[float, float, float] = (0.125, 0.140, 0.155)

    @property
    def axles(self):
        if self.trailer:
            return [('front', 0.58), ('rear', -0.58)]
        if self.extension:
            return [('front', 1.49), ('middle', -1.425), ('rear', -1.425-self.extension)]
        return [('front', 1.49), ('rear', -1.425)]

    @property
    def centers(self):
        return {name[0]+side:(s*self.track/2, self.radius, z)
                for name,z in self.axles for side,s in [('r',-1), ('l',1)]}

    @property
    def rig(self):
        if self.crane:
            return 'crane_rig.toml'
        if self.tipper:
            return 'tipper_rig.toml'
        if self.plow:
            return 'plow_rig.toml'
        if self.trailer:
            return 'trailer_rig.toml'
        return 'carriers.toml' if self.pods else 'tandem.toml' if self.extension else 'road.toml'

    @property
    def pin(self):
        # The drop receiver keeps the trailer eye at stock height even on the lift kit.
        return [0, .595, -2.575-self.extension]

    @property
    def winch(self):
        return [0, .502+self.lift, 2.324]

    @property
    def widen(self):
        return max(0., (self.track+self.width)/2-.964)

    @property
    def wheelbase(self):
        return self.axles[0][1]-self.axles[-1][1]


FLEET = (
    Spec('g350d','dq_station_wagon45','Mercedes-Benz G 350 d Station Wagon 4.5',
         (.345,.390,.261), .080,.450,.310,1.690,175,3300,5.48,6.65,34.7,33,.305,1.93,
         keyed=.18),
    Spec('lift','dq_g350d_lift','G 350 d 4x4 | High Trail',
         (.765,.604,.361), .250,.515,.365,1.845,135,3500,6.35,7.10,28.0,32,.365,1.81,
         keyed=.32, rims=(.150,.165,.180)),
    Spec('tracks','dq_g350d_tracks','G 350 d | Snowcat',
         (.274,.497,.615), .235,.503,.415,2.090,70,3920,7.85,7.20,16.0,28,.332,1.88,
         pods=True, keyed=.44, rack=(.150,.170,.190)),
    Spec('six','dq_g350d_6x6','G 350 d 6x6 | Expedition',
         (.645,.227,.130), .170,.475,.340,1.790,150,4320,6.40,7.60,24.0,34,.338,1.90,
         extension=1.18, keyed=.30),
    Spec('crane','dq_g350d_crane','G 350 d 6x6 | Recovery Crane',
         (.840,.560,.120), .170,.475,.340,1.790,155,4580,6.60,7.90,22.0,34,.338,2.02,
         extension=1.18, keyed=.30, crane=True,
         bumpers=(.165,.185,.205), rack=(.140,.160,.180), rims=(.160,.175,.190)),
    Spec('tipper','dq_g350d_tipper','G 350 d 6x6 | Heavy Tipper',
         (.205,.310,.425), .170,.475,.340,1.790,160,4450,6.55,7.80,23.0,34,.338,2.00,
         extension=1.18, keyed=.30, tipper=True,
         bumpers=(.155,.172,.188), rack=(.135,.152,.168), rims=(.175,.190,.205)),
    Spec('plow','dq_g350d_plow','G 350 d 4x4 | Utility Plow',
         (.855,.365,.075), .170,.475,.345,1.790,145,3850,6.35,7.40,26.0,33,.335,1.94,
         keyed=.38, plow=True,
         bumpers=(.145,.160,.175), rack=(.135,.150,.165), rims=(.165,.180,.195)),
    Spec('trailer','dq_g350d_trailer','G 350 d | Expedition Ramp Trailer',
         (.345,.390,.261), .000,.420,.285,1.720,260,1850,1.0,1.0,28.0,0,.0,5.4,
         keyed=.16, trailer=True,
         bumpers=(.155,.175,.195), rack=(.135,.152,.168), rims=(.145,.160,.175)),
)


def hull(spec):
    """Box dimensions are half extents. Only the front skid is rotated, rising towards +Z."""
    length=spec.extension
    def box(size, at, radius=.018, pitch: float=0):
        x,y,z=at
        result=dict(box=list(size),at=[x,y+spec.lift,z],radius=radius)
        if pitch:
            result['rot_deg']=[pitch,0,0]
        return result
    # The old 3.98 m flat underbody hung out past the front axle. End the
    # horizontal section just behind it and continue on a rounded ramp.
    return [
        box((.524,.124,1.57+length/2),(0,.475,-.18-length/2),.039),
        box((.85,.348,.82),(0,.885,0),.035),
        box((.846,.145,.651),(0,1.11,1.453)),
        box((.845,.147,.719+length/2),(0,1.108,-1.54-length/2)),
        box((.837,.368,1.409+length/2),(0,1.633,-.836-length/2)),
        box((.488,.072,.471),(0,.512,1.758),.031,-12.5),
        box((.882,.193,.13),(0,.772,2.058),.043),
        box((.333,.092,.105),(0,.545,2.155),.042,-14.0),
        box((.905,.121,.14),(0,.631,-2.206-length),.031),
        box((.347,.336,.126),(.105,1.311,-2.414-length),.05),
        box((.79,.048,1.35+length/2),(0,2.138,-.79-length/2)),
        box((.358,.135,.355),(0,2.323,-1.2)),
    ]


def vehicle(spec, lights):
    if getattr(spec, 'trailer', False):
        import trailer_kit
        return trailer_kit.trailer_vehicle(spec)
    d=tomllib.loads(TEMPLATE.read_text('utf8'))
    dy=spec.lift; ext=spec.extension
    is_crane=bool(getattr(spec, 'crane', False))
    is_tipper=bool(getattr(spec, 'tipper', False))
    is_plow=bool(getattr(spec, 'plow', False))
    d['name']=spec.label
    d['model'].update(
        file=spec.file+'.mesh',
        rig=spec.rig,
        walk=spec.file+'.walk.toml',
        coarse=spec.file+'.coarse',
        walk_bodies=['frame'],
        frames=[dict(body='frame')],
        paint={
            'bodywork': list(spec.paint),
            'fenders': list(getattr(spec, 'fenders', (0.135, 0.150, 0.165))),
            'bumpers': list(getattr(spec, 'bumpers', (0.155, 0.175, 0.195))),
            'rack': list(getattr(spec, 'rack', (0.130, 0.150, 0.165))),
            'rims': list(getattr(spec, 'rims', (0.125, 0.140, 0.155))),
        },
    )
    if spec.pods:
        d['scripts']['render']='snowcat.luau'
    body=d['body'][0]
    body.update(mass=spec.mass, center_of_mass=[0,.704+.47*dy, -.548 if ext else .015],
                inertia_box=[.965+spec.widen*.6,.81,2.20+ext/2], friction=.37,
                damping={'linear':.024, 'angular':.30 if ext else .265},shape=hull(spec))
    wheels=d['wheels']
    wheels.update(radius=spec.radius, width=spec.width, mass=105 if spec.pods else 64 if dy>.1 else 53,
                  suspension_min=spec.travel-(.167 if dy>.1 else .148),suspension_max=spec.travel,
                  suspension_freq=spec.spring,suspension_damping=.81,tyre_pressure=spec.pressure,
                  tyre_freq=5.7,friction=1.55 if spec.pods else 1.41,
                  longitudinal_friction=1.17,lateral_friction=.86 if ext else .91,
                  keyed=getattr(spec, 'keyed', .18),
                  shear_gain=4.45 if spec.pods else 3.6, compact_depth=.14 if spec.pods else .105,
                  rolling_resistance=.024 if spec.pods else .016)
    # flat_length is a per-wheel field, rejected by Dirt Town on [wheels].
    top=spec.radius+spec.travel-9.81/(2*pi*spec.spring)**2
    d['axle']=[dict(name=name,body='frame',mount='strut',track=spec.track,y=top,z=z) for name,z in spec.axles]
    if ext:
        # Dirt Town rates struts over two support lines. The rear pair is a
        # tandem, not two independent lines. Both axles are still powered.
        d['bogie']=[dict(name='balance',axles=['middle','rear'],pitch_max_deg=7,rate=.82)]
    driver=d['seat'][0]
    driver['eye'][1]+=dy
    driver['chase_focus']['at']=[0,1.1+dy,-.18-ext/2]
    driver['chase_distance_scale']=1.10+.15*ext+.2*dy
    for passenger in d['passenger_seat']:
        passenger['at'][1]+=dy
    for panel in d['panel']:
        panel['at'][1]+=dy
        if panel['name']=='panel_door_rear':
            panel['at'][2]-=ext
    d['engine'][0]['flood']['at'][1]+=dy
    drive=d['road_drive'][0]
    drive.update(axles=[n for n,_ in spec.axles],differential_ratio=spec.diff,
                 gear_ratios=[spec.first,4.08,2.74,1.92,1.42,1.12,.92,.76,.61],
                 reverse_ratios=[-5.69],torque_curve=[.81,1.0,.77],limited_slip=5.8,
                 brake_torque=5600 if dy>.10 else 4900,steer_max_deg=spec.steer,
                 steer_rate=1.12 if spec.pods else 1.35,max_speed=spec.top_speed,
                 range_box=True)
    hitch=d['hitch'][0]
    hitch['at']=spec.pin
    if ext:
        hitch['takes']=['forward_station','trailer','bale_trailer','screener','wheeled_crusher']
    d['winch']['mount']=spec.winch
    d['winch']['remote_mount'][1]+=dy
    for eye in d['recovery']:
        eye['at'][1]+=dy
        if eye['side']=='rear':
            eye['at'][0]=.35 if eye['at'][0]>0 else -.35
            eye['at'][2]-=ext
    d['warning_light']['at'][1]+=dy
    d['lamp']=[l for l in d['lamp'] if l.get('kind') not in ('tail','backup')]
    for light in d['lamp']:
        light['at'][1]+=dy
    for kind,(x,y,z) in lights:
        d['lamp'].append(dict(part='body', kind=kind, at=[x,y+dy,z-ext],aim=[0,-.08,-1]))
    d['exhaust']['at'][1]+=dy
    d['exhaust']['at'][2]-=ext
    if is_crane:
        import crane_kit
        d=crane_kit.crane_vehicle_patch(d, spec)
    elif is_tipper:
        import tipper_kit
        d=tipper_kit.tipper_vehicle_patch(d, spec)
    elif is_plow:
        import plow_kit
        d=plow_kit.plow_vehicle_patch(d, spec)
    # Append after the specialised tools; keep all existing input indices.
    d['control'].append(dict(name='close_panels', label='Close all panels', kind='press', key='Home'))
    driver_panel = next(p for p in d['panel'] if p['name'] == 'panel_door_l')
    driver_panel['controls'].append('close_panels')
    return d


def val(x):
    if isinstance(x,dict):
        return '{ '+', '.join(f'{key} = {val(v)}' for key,v in x.items())+' }'
    if isinstance(x,list):
        delim=',\n  ' if len(x)>4 and isinstance(x[0],dict) else ', '
        return '['+delim.join(val(v) for v in x)+']'
    if isinstance(x,float):
        x=round(x,6)
    return json.dumps(x,allow_nan=False)


def text_table(data):
    lines=['# Generated by tools/build.py from tools/vehicle_template.toml and fleet.py.']
    def fields(values):
        for name,value in values.items():
            if isinstance(value,dict) and name in ('paint','rim'):
                continue
            lines.append(f'{name} = {val(value)}')
    for k,v in data.items():
        if isinstance(v,list):
            for item in v:
                lines.extend(['',f'[[{k}]]']); fields(item)
                if 'rim' in item:
                    lines.append('[driver.rim]'); fields(item['rim'])
        elif isinstance(v,dict):
            lines.extend(['',f'[{k}]']);fields(v)
            if 'paint' in v:
                lines.append('[model.paint]');fields(v['paint'])
        else:
            lines.append(f'{k} = {val(v)}')
    return '\n'.join(lines)+'\n'


def write_table(filename,data):
    text=text_table(data)
    # Reject missing keys, invalid TOML or relocation of nested blocks.
    assert json.loads(json.dumps(data,default=float),parse_float=lambda s:round(float(s),6))==tomllib.loads(text)
    (DST/filename).write_bytes(text.encode('utf8'))


def rig_rows(spec):
    if getattr(spec, 'trailer', False):
        import trailer_kit
        return trailer_kit.trailer_rig_rows(spec)
    rig: dict[str,list]={'road_wheel':[dict(part=name,wheel=i) for i,name in enumerate(spec.centers)]}
    if spec.pods:
        rig['rigid_axle']=[dict(part='carrier_'+k,wheels=[i,i+1],frame=0) for k,i in [('f',0),('r',2)]]
    else:
        ext=spec.extension
        rig['rigid_axle']=[
            dict(part='axle_'+name[0], wheels=[2*i, 2*i+1], frame=0)
            for i,(name,_) in enumerate(spec.axles)
        ]
        ratio=-6.5 if ext else -5.8
        rig['driveshaft']=[
            dict(tube='shaft_f', slip='shaft_f_pin', stubs=['shaft_f_in','shaft_f_out'],
                 wheel=0, ratio=ratio, frame=0, up='y'),
            dict(tube='shaft_r', slip='shaft_r_pin', stubs=['shaft_r_in','shaft_r_out'],
                 wheel=2, ratio=ratio, frame=0, up='y'),
        ]
        if ext:
            rig['driveshaft'].append(
                dict(tube='shaft_inter', slip='shaft_inter_pin', stubs=['shaft_inter_in','shaft_inter_out'],
                     wheel=4, ratio=ratio, frame=0, up='y')
            )
            z_mid=round(-1.425 - ext/2.0, 6)
            by=round(spec.radius + 0.02, 6)
            rig['beam']=[
                dict(part='bogie_r', frame=0, at=[-0.465, by, z_mid], axis=[1.0, 0.0, 0.0], angle=0),
                dict(part='bogie_l', frame=0, at=[0.465, by, z_mid], axis=[1.0, 0.0, 0.0], angle=1),
            ]
    if getattr(spec, 'crane', False):
        import crane_kit
        rig.update(crane_kit.crane_rig_rows(spec))
    elif getattr(spec, 'tipper', False):
        import tipper_kit
        rig.update(tipper_kit.tipper_rig_rows(spec))
    elif getattr(spec, 'plow', False):
        import plow_kit
        rig.update(plow_kit.plow_rig_rows(spec))
    return rig


def write_rig(spec):
    write_table(spec.rig, rig_rows(spec))


def manifest():
    return dict(format=2,id='dq_g350d_sw45',name='G 350 d | Station Wagon 4.5 Pack',
                author='druidqwerty',version=REVISION,
                item=[dict(id=s.id,file=s.file+'.toml') for s in FLEET])


def payload():
    import audio_synth
    return sorted({
        'mod.toml',
        'engine_load.luau',
        'snowcat.luau',
        'cab.luau',
        'doors_step.luau',
        'crane_step.luau',
        'plow_step.luau',
        'trailer_step.luau',
        *audio_synth.AUDIO_FILES,
        *(s.rig for s in FLEET),
        *(s.file+ext for s in FLEET for ext in ('.mesh','.toml','.walk.toml','.coarse')),
    })
