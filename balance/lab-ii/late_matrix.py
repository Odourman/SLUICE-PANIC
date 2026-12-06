from matrix_isolated import job
import concurrent.futures
if __name__=='__main__':
 ts=[('LATE_RAMP',m,p,s,23000 if p=='precision' else 18000) for s in (3041,5176) for p in ('precision','typical') for m in (0,1)]
 ts += [(v,m,p,s,23000 if p=='precision' else 18000 if p=='typical' else 6000) for s in (17041,23011) for p in ('precision','typical','pixel') for v in ('E1E','FLOW_OPT','LATE_RAMP') for m in (0,1)]
 print('TASKS',len(ts),flush=True)
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:list(ex.map(job,ts))
 print('FINISHED',flush=True)
