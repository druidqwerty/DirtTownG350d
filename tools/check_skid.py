"""Intersect the exported tyre triangles and skid/bumper geometry at ride height and full bump."""
import struct
import math
import numpy as np
from check import MOD,decode,table


def triangles(data,parts,name):
    _,_,n,k,nv,_=struct.unpack_from('<4s5I',data)
    po=24+64*n;vo=po+20*k;io=vo+28*nv
    vertices=np.frombuffer(data,'<f4',nv*7,vo).reshape(nv,7)
    for j in range(k):
        node,_,first,count,base=struct.unpack_from('<5I',data,po+20*j)
        if list(parts)[node]!=name:continue
        ix=base+np.frombuffer(data,'<u4',count,io+4*first).reshape(-1,3)
        yield vertices[ix,:3]+parts[name]


def pierce(t,u):
    """Vectorised edge-triangle tests for paired triangles; ignore coplanar edges."""
    v=u[:,1]-u[:,0];w=u[:,2]-u[:,0]
    for a,d in zip(t.transpose(1,0,2),(np.roll(t,-1,axis=1)-t).transpose(1,0,2)):
        h=np.cross(d,w);det=(v*h).sum(1);det[np.abs(det)<1e-13]=np.nan
        delta=a-u[:,0];x=(delta*h).sum(1)/det;q=np.cross(delta,v)
        y=(d*q).sum(1)/det;r=(w*q).sum(1)/det
        hits=np.flatnonzero((r>1e-5)&(r<1-1e-5)&(x>1e-5)&(y>1e-5)&(x+y<1-1e-5))
        if len(hits):
            i=hits[0];return a[i]+d[i]*r[i]
    return None


def inspect_car(key):
    car=table(key+'.toml');buf=(MOD/car['model']['file']).read_bytes();parts,_,_=decode(buf)
    body=np.vstack(list(triangles(buf,parts,'body')))
    # Test the forward sector of each front wheel, not the axle/strut joint.
    body=body[body[:,:,2].max(1)>1.8]
    for name in ['fl','fr']:
        hub=parts[name];bump=car['axle'][0]['y']-car['wheels']['suspension_min']-hub[1]
        tyres=np.vstack(list(triangles(buf,parts,name)))
        for deg in (0,15,-15,car['road_drive'][0]['steer_max_deg'],-car['road_drive'][0]['steer_max_deg']):
            a=math.radians(deg);c,s=math.cos(a),math.sin(a)
            wh=(tyres-hub)@np.array([[c,0,-s],[0,1,0],[s,0,c]])+hub
            wh=wh[wh[:,:,2].max(1)>1.8]
            for b in (0,bump):
                wheel=wh+[0,b,0];lo=wheel.min(1);hi=wheel.max(1)
                ts=body[((body.max(1)>lo.min(0))&(body.min(1)<hi.max(0))).all(1)]
                for start in range(0,len(ts),96):
                    subset=ts[start:start+96]
                    m=np.ones((len(subset),len(lo)),dtype=bool)
                    for j in range(3):
                        m&=subset[:,:,j].min(1)[:,None]<hi[:,j];m&=subset[:,:,j].max(1)[:,None]>lo[:,j]
                    i,k=np.nonzero(m)
                    if not len(i):continue
                    for aa,bb in [(subset[i],wheel[k]),(wheel[k],subset[i])]:
                        pt=pierce(aa,bb)
                        if pt is not None:raise AssertionError((key,name,deg,b,pt,subset[i[0]]))
    print('PASS',key,'front tyre / skid and bumper, both wheels, five steering angles, two compression settings')


if __name__=='__main__':
    for key in ('g350d','lift','six'):inspect_car(key)
