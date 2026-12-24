"""Independent offline integration tests on the files loaded by Dirt Town."""
import math
import re
import struct
from pathlib import Path
import numpy as np
import sys
if sys.version_info >= (3, 11):
    import tomllib
else:
    from pip._vendor import tomli as tomllib

MOD = Path(__file__).resolve().parents[1]/'dq_g350d_45'


def table(name):
    assert Path(name).name == name
    return tomllib.loads((MOD/name).read_text('utf8'))


def decode(buf):
    tag, ver, nparts, ndraw, nv, ni = struct.unpack_from('<4s5I',buf)
    assert (tag,ver)==(b'DIGM',4) and 0 < nparts <= 1024 and ndraw>0
    po=24+64*nparts; vo=po+20*ndraw; io=vo+28*nv; tail=io+4*ni
    ncolors=struct.unpack_from('<I',buf,tail)[0]
    assert tail+4+32*ncolors+4*ndraw==len(buf)
    def name(raw):
        assert 0 in raw
        return raw.split(b'\0')[0].decode('ascii')
    colors=[name(buf[tail+4+32*j:tail+36+32*j]) for j in range(ncolors)]
    paint=struct.unpack_from(f'<{ndraw}i',buf,tail+4+32*ncolors)
    pos={}; nodes=[]; geo={}; slots=set()
    for j in range(nparts):
        label,parent,*xf=struct.unpack_from('<32si7f',buf,24+64*j)
        label=name(label);assert label and label not in pos and -1<=parent<j
        assert xf[3:]==[0,0,0,1] and np.max(np.abs(xf[:3]))<20
        pos[label]=np.array(xf[:3])+(pos[nodes[parent]] if parent>=0 else 0)
        nodes.append(label)
    raw=np.frombuffer(buf,'<f4',nv*7,vo).reshape(nv,7)
    assert np.all(np.isfinite(raw[:,:6])) and np.abs(raw[:,:3]).max()<20
    assert np.allclose(np.linalg.norm(raw[:,3:6],axis=1),1,atol=1e-5)
    draws=[struct.unpack_from('<5I',buf,po+20*i) for i in range(ndraw)]
    used=0
    for j,(node,slot,first,count,base) in enumerate(draws):
        label=nodes[node];slots.add(slot)
        assert first==used and count>0 and count%3==0
        used+=count
        stop=draws[j+1][4] if j+1<ndraw else nv
        assert 0<=base<stop<=nv
        assert (slot==0 and 0<=paint[j]<ncolors) or (slot in (5,10) and paint[j]==-1)
        idx=np.frombuffer(buf,'<u4',count,io+4*first).reshape(-1,3)
        assert idx.max()<stop-base
        v=raw[base:stop,:6];tri=v[idx];a,b,c=tri[:,:,:3].transpose(1,0,2)
        cross=np.cross(b-a,c-a)
        assert (np.sum(cross*tri[:,:,3:].mean(1),axis=1)>0).all(), (label,'bad winding')
        geo.setdefault(label,[]).append(v[:,:3]+pos[label])
    assert used==ni and slots=={0,5,10}
    print(f'PASS DIGM v4: {nparts} nodes, {ndraw} draws, {nv} vertices, {ni//3} valid triangles')
    return pos,{key:np.concatenate(val) for key,val in geo.items()},colors


def check():
    pack=table('mod.toml'); item,=pack['item']; assert pack['format']==2
    for key in (pack['id'],item['id']):
        assert re.fullmatch('[a-z][a-z0-9_]+',key) and not re.search('_[0-9]+$',key)
    car=table(item['file']); model=car['model']; rig=table(model['rig'])
    assert car['scripts']=={'render': 'engine_load.luau'}
    assert {p.name for p in MOD.iterdir()}=={'mod.toml',item['file'],model['rig'],model['file'],car['scripts']['render']}
    voice,=car['engine_voice']; transmission,=car['drive_voice']
    assert voice['engine']==car['engine'][0]['name'] and voice['name']=='six'
    assert voice['cylinders']==6 and voice['firing_order']==[1,5,3,6,2,4]
    assert len(voice['runners_m'])==6 and len(voice['block_modes_hz'])==5
    assert voice['gain']==.8 and voice['load_lift']==.4 and 0 < voice['intake'] < .5
    assert all(0 < voice[key] < 1 for key in ('fan','cab_fan','knock','valves','turbo'))
    assert 0 < transmission['driveline_whine'] < transmission['driveline_hiss'] < .03
    assert 'samples' not in voice and 'start' not in voice
    print(f"PASS native diesel mix: {20*math.log10(voice['gain']):.2f} dB gain, intake and speed layer")
    parts,geo,paints=decode((MOD/model['file']).read_bytes())
    assert model['axes']==['left','up','forward'] and paints==list(model['paint'])
    frame,=car['body'];main=geo[frame['part']];assert frame['name']=='frame'
    driver,=car['driver'];seat,=car['seat'];assert driver['seat']==seat['name'] and driver['on']==seat['part']
    assert len(car['passenger_seat'])==3 and seat['part'] in parts and seat['body']==frame['name']
    for ref in driver['hands']+driver['feet']:
        assert ref['part'] in geo and ref['part']+'_'+ref['mark'] in parts
    assert all(p in geo for p in model['inside'])
    print('PASS seat, cabin, four places, steering and pedals')
    controls={ctrl['name']:ctrl for ctrl in car['control']}
    assert len(controls)==len(car['control'])==len({c['key'] for c in controls.values()})
    def check_input(path,kind,key):
        ref,attr=path.split('.')
        assert attr=='value' and controls[ref]['kind']==kind and controls[ref]['key']==key
    drive,=car['road_drive'];engine,=car['engine'];assert drive['engine']==engine['name'] and engine['seat']==seat['name']
    for field,kind,key in [('throttle','axis','W / S'),('steer','axis','A / D'),('brake','hold','Space'),('park','toggle','P')]:
        check_input(drive[field],kind,key)
    assert len(drive['gear_ratios'])==9 and drive['four_wheel_drive'] and drive['axles']==[a['name'] for a in car['axle']]
    w=car['wheels'];assert len(rig['road_wheel'])==4
    assert abs(car['axle'][0]['z']-car['axle'][1]['z']-2.85)<1e-6
    assert sorted(row['wheel'] for row in rig['road_wheel'])==[0,1,2,3]
    for row in rig['road_wheel']:
        idx=row['wheel'];name=row['part']; axle=car['axle'][idx//2]
        assert axle['body']==frame['name']
        assert np.allclose(parts[name],[(1 if idx%2 else -1)*axle['track']/2,w['radius'],axle['z']])
        relative=geo[name]-parts[name]
        r=np.linalg.norm(relative[:,1:],axis=1).max()
        assert abs(r-w['radius'])<.003 and abs(np.ptp(relative[:,0])-w['width'])<.01
        assert axle['y']-w['suspension_min']+r<.969
        static=axle['y']-w['suspension_max']+9.81/(2*math.pi*w['suspension_freq'])**2
        assert abs(static-w['radius'])<.01
    print('PASS 2.85 m wheelbase, 4x4 / 9 gears, wheel radius, arch clearance and controls')
    pin,=car['hitch'];assert 'forward_station' in pin['takes'] and pin['body']==frame['name']
    assert pin['brake']==drive['name']+'.brake' and 0<pin['ask_reach']<=pin['keep_reach']
    check_input(pin['couple'],'press','T')
    x,y,z=pin['at']; assert x==0 and z<0
    assert np.linalg.norm(main-[x,y+.101,z],axis=1).min()<.005
    for box in frame['shape']:
        top=np.add(box['at'],box['box']);bot=np.subtract(box['at'],box['box'])
        if bot[2]<z+.21:assert bot[1]>y+.21
    print('PASS physical hitch, HQ drawbar, trailer brake and spare clearance')
    winch=car['winch'];check_input(winch['lever'],'axis','R / F')
    assert controls['reel']['ends']==['pay out','reel in']
    assert 5000<=winch['rated']<=200000 and 3<=winch['max_length']<=60
    assert 0.02<=winch['rate']<=1 and winch['rate']<winch['free_rate']<=3
    assert winch['mount'][2]>main[:,2].max() and abs(winch['mount'][0])<1e-6
    assert np.allclose(parts['fairlead'],winch['mount'])
    assert winch['mount'][1]-winch['home_m']>.30
    # The actual outlet is a gap between two horizontal rollers, not a vertex.
    gap=geo['fairlead']-winch['mount']
    guide=gap[(abs(gap[:,0])<.136) & (gap[:,2]>-.04)]
    assert len(guide)>0 and guide[:,1].min()<-.05 and guide[:,1].max()>.05
    assert np.linalg.norm(guide[:,:2],axis=1).min()>winch['rope_radius']*3
    # Each roller is a single cylinder, with vertices on its two end rings only.
    for sign in (-1,1):
        ends=gap[np.isclose(abs(gap[:,0]),.1335) & (abs(gap[:,1]-sign*.047)<.018) & (abs(gap[:,2]+.032)<.018)]
        assert ends[:,0].min()<-.13 and ends[:,0].max()>.13
        assert np.allclose(ends.mean(axis=0),[0,sign*.047,-.032],atol=.001)
    assert np.linalg.norm(main-winch['remote_mount'],axis=1).min()<.09
    assert {r['side'] for r in car['recovery']}=={'front','rear'}
    print('PASS front fairlead, remote cradle, 54 kN / 30 m winch, four recovery points')
    # Native housing geometry is not in the DIGM. Check the original oversized
    # +390 mm bound head-on, and keep the actual socket and hanging hook unchanged.
    badge=geo['grille_badge']; plate=geo['rear_plate']
    assert np.allclose(parts['grille_badge'], [0, 1.017, 2.232], rtol=0, atol=1e-6)
    assert np.allclose([badge[:,1].min(), badge[:,1].max()], [.896, 1.138], atol=1e-5)
    assert winch['mount']==[0, .502, 2.324] and winch['home_m']==.18
    visible=badge[badge[:,2]>2.229]
    assert len(visible)>400 and np.ptp(visible[:,0])>.22
    assert np.max(np.abs(visible[:,0]))<.12
    oversize_top=winch['mount'][1]+.39
    assert badge[:,1].min() > oversize_top and geo['fairlead'][:,1].max()<.75
    # Low-angle estimate only: rev 3/4 gameplay pictures suggest ~790 mm above
    # ground, allow another 20 mm. Do not treat this as an in-game visibility test.
    top=.810
    depth=winch['mount'][2]+.095-visible[:,2]
    def projected_gap(deg):
        return np.min(visible[:,1]-top-depth*math.tan(math.radians(deg)))
    assert projected_gap(15)>.035 and projected_gap(20)>.020
    assert plate[:,0].min()>.46 and plate[:,1].max()<.71 and plate[:,2].max()<-2.364
    print(f'PASS grille centre 1017 mm; estimated clearance at 20 deg: {projected_gap(20)*1000:.1f} mm')

if __name__=='__main__':check()
