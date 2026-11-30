"""Entrada de compatibilidad para la corrida vigente de N04–N06."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.inputs import load_inputs
from scripts.run_validated_analysis import run
if __name__=='__main__':run(pilot=True)
