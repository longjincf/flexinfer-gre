from verify import *
import statistics as st
def write(name,items):
 with open(name,'w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=items[0].keys());w.writeheader();w.writerows(items)
def extract(d):
 q=load(d/'request.json');a=load(d/'actual.json');s=load(d/'samples.json');r=load(d/'result.json')
 err=(d/'stderr').read_text(errors='replace')
 def field(k):
  v=re.findall(k,err)
  return v[-1] if v else ''
 temp=[int(x[1])/1000 for x in s if x[1]]
 freq=[int(i)/1000 for x in s for i in x[2] if i]
 lock=[int(x[3][0]) for x in s if len(x[3])==2]
 rates={('pp' if x['n_prompt'] else 'tg'):st.mean(1e9*(x['n_prompt']+x['n_gen'])/v for v in x['samples_ns']) for x in r}
 return dict(id=d.name,phase='formal' if q['plan'] else q['kind'] if q['kind']!='bench' else 'pilot',model=q['sha'][:12],am=q['am'],tp=q['tp'],n=q['n'],reps=q['r'],rc=a['rc'],seconds=round(a['seconds'],4),rss_KiB=a['rss_kib'],major=a['major'],minor=a['minor'],read_B=next(iter(re.findall(r'read_bytes: (\d+)',a['io'])),''),peak_C=max(temp,default=''),median_MHz=st.median(freq) if freq else '',VmLck_KiB=max(lock,default=''),direct=a['direct'],mapped=a['mapped'],effective_GiB=field(r'effective weight budget=([\d.]+)'),minimum_GiB=field(r'min_stream_window=([\d.]+)'),kv_plan_MiB=field(r'kv_cache=([\d.]+) MB'),kv_actual_MiB=field(r'CPU KV buffer size =\s*([\d.]+)'),mode=field(r'loading mode=([^,]+)'),workers=field(r'\] prefetch threads=(\d+)'),reported_tensors=field(r'streaming tensors=(\d+)'),release=field(r'release_after_use=(\w+)'),locked_plan_GiB=field(r'locked=([\d.]+)'),pp_tok_s=rates.get('pp',''),tg_tok_s=rates.get('tg',''))
if __name__=='__main__':
 ds=sorted(P('raw').iterdir(),key=lambda d:load(d/'request.json')['requested'])
 rows=[extract(d) for d in ds]
 write('runs.csv',rows)
