exec(open('tests/logic.py').read().split('H, p, s = new()')[0])
H,p,s=new(); s.box=(1920,0,3840,1080)
p.items=[I('Button','Left',rect=(10,10,20,20)),I('Button','Right',rect=(2000,10,2020,20))]
o=H.describe(); assert 'Right' in o and 'Left' not in o
H.shot=(0,0,1); assert 'told you not to use' in do(H,{'op':'click','x':100,'y':50}) and not p.ev
do(H,{'op':'click','name':'Right'}); assert p.ev==[('click',2010,15)]
assert h.fit(s.box,3000,2000)==(2016,81,1728,918) and h.fit((-1280,0,0,720),400,300)==(-840,210,400,300)
print('screen rules ok')
