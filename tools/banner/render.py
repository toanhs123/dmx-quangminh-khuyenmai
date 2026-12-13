import asyncio,base64,json,sys,os
from playwright.async_api import async_playwright
D=os.path.dirname(os.path.abspath(__file__))
def vnd(n):return f"{n:,}".replace(',','.')
PR=json.load(open(os.path.join(D,'products.json')))
P={k:(v['loai'],v['dungtich'],v['model'],v['gia'],v['giagoc'],os.path.join(D,'img',v['anh']),v['ten']) for k,v in PR.items()}
BR={k:v['hang'] for k,v in PR.items()}
ST={'qm':('ĐIỆN MÁY XANH QUANG MINH','Đường Võ Văn Kiệt, Xã Quang Minh, Hà Nội · Gần Mê Linh Plaza','0988 413 230'),
    'vk':('ĐIỆN MÁY XANH VĂN KHÊ','Thôn Khê Ngoại, Xã Mê Linh, Hà Nội','0353 618 989'),
    'un':('ĐIỆN MÁY XANH UY NỖ','Cạnh Lan Chi Mart Đông Anh · Thôn Đản Mỗ, Xã Đông Anh, Hà Nội','0383 186 392')}
B64={}
def img(f):
  if f not in B64:B64[f]=base64.b64encode(open(f,'rb').read()).decode()
  return B64[f]
def scene(t):
  if t=='room':
    bottles=''.join(f'<div class="bottle" style="left:{x}px;height:{h}px"></div>' for x,h in ((40,70),(90,90),(150,60),(240,80)))
    return ('<div class="scene room"><div class="wall"></div><div class="win"><i style="left:160px;top:0;bottom:0;width:8px"></i><i style="left:0;right:0;top:300px;height:8px"></i></div><div class="rays"></div>'
      f'<div class="shelf">{bottles}</div><div class="counter"><i style="left:360px"></i><i style="left:720px"></i></div><div class="floor"></div>'
      '<div class="leaf" style="left:-60px;bottom:40px;width:200px;height:130px;transform:rotate(-30deg)"></div><div class="leaf" style="right:-50px;bottom:120px;width:180px;height:120px;transform:rotate(40deg)"></div></div>')
  return ('<div class="scene sky"><div class="wall"></div><div class="beam"></div><div class="rays"></div><div class="floor"></div><div class="floor2"></div>'
    '<div class="leaf" style="left:40px;top:420px;width:90px;height:60px;transform:rotate(-20deg)"></div><div class="leaf" style="right:60px;top:340px;width:110px;height:70px;transform:rotate(30deg)"></div><div class="leaf" style="right:200px;top:120px;width:60px;height:40px;transform:rotate(10deg);filter:blur(9px)"></div></div>')
def build(theme,items,st):
  sn,sa,sp=st
  h=scene(theme)
  h+=f'<div class="banner"><b>{sn}</b><s>Siêu thị điện máy gần bạn · Lắp đặt miễn phí · Trả chậm 0%</s></div>'
  cx=[275,805]
  for i,k in enumerate(items):
    l1,cap,model,s,o,f,_=P[k]; c=cx[i]
    l1x=l1
    h+=f'<div class="ttl" style="left:{c-260}px;top:160px"><div class="l1">{l1x}</div><br><div class="l2"><b>{cap}</b> {BR[k]} {model}</div></div>'
    h+=f'<div class="sh" style="left:{c-190}px;width:380px;top:822px"></div>'
    h+=f'<div style="position:absolute;left:{c-230}px;width:460px;top:290px;height:555px;display:flex;justify-content:center;align-items:flex-end"><img class="pr" style="position:static;height:{530 if l1.startswith('Tủ') else 455}px;width:auto;max-width:470px;max-height:none" src="data:image/png;base64,{img(f)}"></div>'
    h+=f'<div class="pill" style="left:{c-235}px">{f'<div class="o">{vnd(o)}đ</div>' if o>s else ''}<div class="p">{vnd(s)}đ</div></div>'
  h+=f'<div class="foot"><div class="ad"><em>📍 {sn}</em><br>{sa}</div><div class="ph"><small>GỌI / ZALO</small>{sp}</div></div>'
  return h
async def main():
  POSTS=json.load(open(sys.argv[1])); out=sys.argv[2]; suf=sys.argv[3] if len(sys.argv)>3 else ''; os.makedirs(out,exist_ok=True)
  async with async_playwright() as p:
    b=await p.chromium.launch();pg=await b.new_page(viewport={'width':1080,'height':1080})
    await pg.goto('file://'+os.path.join(D,'tpl2.html'))
    for hh,v in POSTS.items():
      theme,items=v[0],v[1]
      for k,st in ST.items():
        await pg.evaluate('h=>{document.getElementById("root").innerHTML=h;document.querySelectorAll(".ttl .l1,.ttl .l2").forEach(e=>{e.style.whiteSpace="nowrap";e.style.display="inline-block";let f=parseFloat(getComputedStyle(e).fontSize);while(e.offsetWidth>515&&f>18){f-=1;e.style.fontSize=f+"px";e.querySelectorAll("b").forEach(b=>b.style.fontSize=(f*1.22)+"px")}})}',build(theme,items,st))
        await pg.wait_for_timeout(250)
        await pg.screenshot(path=os.path.join(out,f'dmx-{hh}-{k}{suf}.jpg'),type='jpeg',quality=92)
    await b.close()
asyncio.run(main())
