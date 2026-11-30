"""Ejecuta notebooks en procesos limpios. --in-process evita sockets mediante IPython.
El modo por defecto utiliza nbclient/Jupyter; ambos conservan salidas reales
en Resultados/ejecuciones_notebooks/, sin sobrescribir los originales sellados.
"""
import argparse,hashlib,json,shutil,subprocess,sys,tempfile,time,traceback
from pathlib import Path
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
    finally:
        output=ROOT/'Resultados/ejecuciones_notebooks'/path.name
        output.parent.mkdir(parents=True,exist_ok=True)
        nbformat.write(nb,output)
def main():
    p=argparse.ArgumentParser();p.add_argument('--in-process',action='store_true');p.add_argument('--one');args=p.parse_args()
    if args.one:execute(ROOT/args.one,args.in_process);return
    # Los notebooks también producen figuras: aislar toda escritura de la
    # ejecución, conservando los archivos sellados y comprobando las tablas.
    with tempfile.TemporaryDirectory(prefix='thesis-notebooks-') as tmp:
        work=Path(tmp)/'repo'
        shutil.copytree(ROOT,work,ignore=shutil.ignore_patterns('.git','__pycache__','.pytest_cache','checkpoints','ejecuciones_notebooks'))
        execute_all(args,work)

def execute_all(args,work):
    report=[]
    for path in sorted((ROOT/'notebooks').glob('0[1-6]_*.ipynb')):
        print('Ejecutando',path.name,flush=True);start=time.monotonic()
        cmd=[sys.executable,'-m','scripts.execute_notebooks','--one',str(path.relative_to(ROOT))]
        if args.in_process:cmd+=['--in-process']
        result=subprocess.run(cmd,cwd=work)
        evidence=work/'Resultados/ejecuciones_notebooks'/path.name
        if evidence.exists():
            target=ROOT/'Resultados/ejecuciones_notebooks'/path.name
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(evidence,target)
        report.append(dict(notebook=path.name,estado='ok' if result.returncode==0 else 'error',segundos=time.monotonic()-start,metodo='IPython' if args.in_process else 'nbclient'))
        (ROOT/'Resultados/actuales/ejecucion_notebooks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
        if result.returncode:raise RuntimeError(f'Fallo en {path.name}')
        print('OK',path.name,flush=True)
    protected=list((ROOT/'src').glob('*.py'))+list((ROOT/'Datos').rglob('*'))+list((ROOT/'notebooks').glob('*.ipynb'))
    protected+=list((ROOT/'Resultados/actuales').glob('*.csv'))+list((ROOT/'Resultados/actuales').glob('*.csv.gz'))
    for path in protected:
        if path.is_file():
            other=work/path.relative_to(ROOT)
            assert hashlib.sha256(path.read_bytes()).digest()==hashlib.sha256(other.read_bytes()).digest(),f'La ejecución alteró {path.relative_to(ROOT)}'
if __name__=='__main__':main()
