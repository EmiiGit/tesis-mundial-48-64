"""La ejecución conserva el original sellado y propaga los errores de celdas."""
import nbformat
import pytest
from scripts import execute_notebooks as runner


@pytest.mark.parametrize('fails', [False, True])
@pytest.mark.parametrize('in_process', [True, False], ids=['in-process', 'jupyter'])
def test_execution_preserves_source_and_records_real_output(tmp_path, monkeypatch, fails, in_process):
    monkeypatch.setattr(runner, 'ROOT', tmp_path)
    source = tmp_path/'notebooks'/'06_example.ipynb'
    source.parent.mkdir()
    code = "raise ValueError('expected failure')" if fails else "print(6 * 7)"
    nbformat.write(nbformat.v4.new_notebook(cells=[nbformat.v4.new_code_cell(code)]), source)
    original = source.read_bytes()
    if fails:
        with pytest.raises(Exception, match='expected failure'):
            runner.execute(source, in_process)
    else:
        runner.execute(source, in_process)
    assert source.read_bytes() == original
    output = nbformat.read(tmp_path/'Resultados/ejecuciones_notebooks'/source.name, 4)
    assert output.cells[0].execution_count == 1
    if fails:
        assert output.cells[0].outputs[-1].output_type == 'error'
    else:
        assert output.cells[0].outputs[0].text == '42\n'
