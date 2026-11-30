"""Ejecuta notebooks en procesos limpios. --in-process evita sockets mediante IPython.
El modo por defecto utiliza nbclient/Jupyter; ambos conservan salidas reales.
"""
import argparse,json,subprocess,sys,time,traceback
import nbformat
from scripts.inputs import ROOT

def execute(path,in_process):
    nb=nbformat.read(path,4)
    try:
        if not in_process:
            from nbclient import NotebookClient
            NotebookClient(nb,timeout=2400,kernel_name='python3',resources={'metadata':{'path':str(ROOT)}}).execute()
        else:
            from IPython.core.interactiveshell import InteractiveShell
            from IPython.utils.capture import capture_output
            shell=InteractiveShell.instance();count=0
            for cell in nb.cells:
                if cell.cell_type!='code':continue
                count+=1;cell.outputs=[];cell.execution_count=count
                with capture_output(stdout=True,stderr=True,display=True) as cap:
                    result=shell.run_cell(cell.source,store_history=True)
                if cap.stdout:cell.outputs.append(nbformat.v4.new_output('stream',name='stdout',text=cap.stdout))
                if cap.stderr:cell.outputs.append(nbformat.v4.new_output('stream',name='stderr',text=cap.stderr))
                for o in cap.outputs:cell.outputs.append(nbformat.v4.new_output('display_data',data=o.data,metadata=o.metadata))
                if result.error_before_exec or result.error_in_exec:
                    error=result.error_before_exec or result.error_in_exec
                    cell.outputs.append(nbformat.v4.new_output('error',ename=type(error).__name__,evalue=str(error),traceback=traceback.format_exception(error)))
                    raise error
        nb.metadata['execution_method']='IPython in-process; fresh Python subprocess per notebook' if in_process else 'nbclient; fresh Jupyter kernel'
    finally:nbformat.write(nb,path)
def main():
    p=argparse.ArgumentParser();p.add_argument('--in-process',action='store_true');p.add_argument('--one');args=p.parse_args()
    if args.one:execute(ROOT/args.one,args.in_process);return
    report=[]
    for path in sorted((ROOT/'notebooks').glob('0[1-6]_*.ipynb')):
        print('Ejecutando',path.name,flush=True);start=time.monotonic()
        cmd=[sys.executable,'-m','scripts.execute_notebooks','--one',str(path.relative_to(ROOT))]
        if args.in_process:cmd+=['--in-process']
        result=subprocess.run(cmd,cwd=ROOT)
        report.append(dict(notebook=path.name,estado='ok' if result.returncode==0 else 'error',segundos=time.monotonic()-start,metodo='IPython' if args.in_process else 'nbclient'))
        (ROOT/'Resultados/actuales/ejecucion_notebooks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
        if result.returncode:raise RuntimeError(f'Fallo en {path.name}')
        print('OK',path.name,flush=True)
if __name__=='__main__':main()
