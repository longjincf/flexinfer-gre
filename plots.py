import csv,statistics as st,math
from pathlib import Path
pairs=list(csv.DictReader(open('pairs.csv')))
stats=list(csv.DictReader(open('summary.csv')))[:2]
assert len(pairs)==10
colors=['#2563a8','#b64b20']
for figure in [1,2]:
 parts=['<svg xmlns="http://www.w3.org/2000/svg" width="744" height="438" viewBox="0 0 960 565"><rect width="960" height="565" fill="#fcfcfa"/><g font-family="Arial,sans-serif" fill="#142938">']
 def label(x,y,t,size=14,anchor='start',color='#142938',weight=400):
  parts.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{color}" font-weight="{weight}">{t}</text>')
 def line(x,y,r,s,color='#d4dee3',width=1):
  parts.append(f'<path d="M{x} {y}L{r} {s}" fill="none" stroke="{color}" stroke-width="{width}"/>')
 def point(x,y,i):
  parts.append(f'<circle cx="{x}" cy="{y}" r="5.7" fill="{colors[i]}" stroke="#fff" stroke-width="1.1" fill-opacity=".83"/>')
 label(48,44,'01   Decode throughput by effective weight budget' if figure==1 else '02   Storage reads and decode throughput',26,weight=700)
 label(48,75,'Ryzen 5 5600   /   SATA SSD   /   Llama 3.2 3B Q4_K_M   /   tg4   /   5 paired blocks per budget',16)
 label(48,114,'Decode · tokens/s',15,weight=700)
 for i,lab in enumerate(['Synchronous','One prefetch thread']):
  point(550+i*167,109,i);label(564+i*167,114,lab,15)
 rates=[float(p[k+'_tok_s']) for k in ['sync','thread'] for p in pairs]
 low=math.floor((min(rates)-.008)*20)/20
 high=math.ceil((max(rates)+.008)*20)/20
 def Y(v):return 427-284*(v-low)/(high-low)
 for j in range(round((high-low)*20)+1):
  v=low+j*.05;y=Y(v);line(105,y,906,y);label(91,y+5,'%.2f'%v,14,'end')
 read=[int(p[k+'_B'])/1e9 for p in pairs for k in ['sync','thread']]
 x0=math.floor(min(read));x1=math.ceil(max(read))
 def X(v):return 134+(v-x0)/(x1-x0)*736
 if figure==2:
  for j in range(x0,x1+1):label(X(j),454,str(j),15,'middle')
 for j,s in enumerate(stats):
  group=[p for p in pairs if p['am']==s['am']]
  cx=310+397*j
  for p in group:
   pts=[]
   for i,k in enumerate(['sync','thread']):
    x=cx+(i-.5)*88+(int(p['block'])-3)*9 if figure==1 else X(int(p[k+'_B'])/1e9)
    pts.append((x,Y(float(p[k+'_tok_s']))))
   if figure==1:line(*pts[0],*pts[1],'#bbc7cf',1.4)
   for i,pt in enumerate(pts):point(*pt,i)
  if figure==1:
   label(cx,456,s['effective_GiB']+' GiB',16,'middle',weight=700)
   for i,k in enumerate(['sync','thread']):
    y=Y(float(s['median_'+k]));x=cx+(i-.5)*88
    line(x-28,y,x+28,y,colors[i],2.7)
    label(x+(i-.5)*75,y+5,'%.3f'%float(s['median_'+k]),14,'end' if i==0 else 'start',colors[i],700)
  else:
   label(X(st.mean(int(p['sync_B'])/1e9 for p in group)),475,s['effective_GiB']+' GiB budget',14,'middle')
 label(505,497,'Effective weight budget' if figure==1 else 'Whole-process read_bytes · GB (10⁹ bytes)',16,'middle',weight=700)
 label(48,537,'Each line pairs one block. Bars indicate medians. Horizontal displacement separates samples.' if figure==1 else '20 processes. Points can overlap. Reads include load, warm-up, pp and tg. No mmap reference shown.',14,color='#475c68')
 Path(f'figure{figure}.svg').write_text(''.join(parts)+'</g></svg>')
