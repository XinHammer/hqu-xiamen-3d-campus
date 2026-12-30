"""Host-only integration checks with deterministic PNG stand-ins. No subprocesses or bpy."""
import json, tempfile, sys, zipfile
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from pathlib import Path
from PIL import Image
import v126_cloud as host
from v126_scan import progress
from v126_hud import STILLS, verify, active

HERE = Path(__file__).resolve().parent


def test():
    records = []

    def fake(binary, folder, env, seal, tag, jobs, w, clay, probe, destination):
        if not jobs:
            return
        records.append((tag, w, jobs))
        for f in jobs:
            p = folder / f'probe_W{w}.png' if probe and f == 605 else destination(f)
            assert not (clay and progress(f) == 1)
            assert not (tag == 'beauty' and progress(f) == 0)
            src = white if clay else color
            p.write_bytes(src)

    def run(folder, trial=False, start=1, end=1800):
        return host.render(None, folder, trial, {}, '0000', start, end)

    assert [host.worker_count(gib) for gib in [12.67, 16, 17, 20, 20.1, 40]] == [2, 2, 2, 2, 3, 3]
    proof = dict(glyphs=verify(), keys=len(STILLS), cards=sum(bool(active(f)[1]) for f in STILLS))
    with tempfile.TemporaryDirectory() as name, patch.object(host, 'execute', fake):
        here = Path(name)

        def png(c):
            path = here / 'source.png'
            Image.new('RGB', (1920, 1080), c).save(path)
            return path.read_bytes()

        white = png((221, 221, 221))
        color = png((55, 95, 150))
        with patch.object(host, 'HERE', here), patch.object(host, 'ram_gib', return_value=12.67):
            qc = here / 'qc'
            info = host.render(None, qc, True, {}, '0000', 1, 1800, '1220,1316')
            assert records == [('qc_beauty', 0, [1220, 1316])] and not info['probe_run']
            assert not (qc / 'probe.json').exists() and 'loop_peak' not in info
            assert set(json.loads((qc / 'stills.json').read_bytes())['frames']) == {'1220', '1316'}
            for foldername in ['raw', 'labeled']:
                assert sorted(x.stem for x in (qc / foldername).glob('*.png')) == ['01220', '01316']
            for f in (1220, 1316):
                assert host.digest(qc / 'raw' / f'{f:05}.png') != host.digest(qc / 'labeled' / f'{f:05}.png')
            proof['incremental'] = info
            book = HERE.parent / 'colab' / 'HQU_Xiamen_V12_6_Colab.ipynb'
            if book.exists():
                source = ''.join(json.loads(book.read_bytes())['cells'][5]['source'])
                if 'probe_run' in source:
                    target = here / 'LOOKDEV_V126'
                    qc.rename(target)
                    mocks = {'IPython.display': SimpleNamespace(Image=MagicMock(), display=MagicMock()), 'ipywidgets': MagicMock()}
                    with patch.dict(sys.modules, mocks):
                        exec(compile(source, 'review_cell', 'exec'), dict(
                            out=here, MODE=target.name, json=json, zipfile=zipfile, hashlib=host.hashlib
                        ))
                    with zipfile.ZipFile(target / 'HQU_V12_6_LOOKDEV_V126_1220_1316.zip') as z:
                        assert z.testzip() is None
                        assert sorted(z.namelist()) == sorted(['stills.json', 'progress.json'] +
                            [f'{kind}/{f:05}.png' for kind in ('raw', 'labeled') for f in (1220, 1316)])
                        proof['incremental_zip'] = z.namelist()
            for value in ('0', '1220,', 'x', '300', '605', '1212', '1260', '1801'):
                try:
                    host.selection(value)
                except ValueError:
                    pass
                else:
                    raise AssertionError(value)
            assert host.selection('1316, 1220,1220') == [1220, 1316]
            records.clear()
            qc1316 = here / 'qc1316'
            info1316 = host.render(None, qc1316, True, {}, '0000', 1, 1800, '1316')
            assert records == [('qc_beauty', 0, [1316])] and not info1316['probe_run']
            assert set(json.loads((qc1316 / 'stills.json').read_bytes())['frames']) == {'1316'}
            assert host.digest(qc1316 / 'raw/01316.png') != host.digest(qc1316 / 'labeled/01316.png')
            proof['incremental_1316'] = info1316
            records.clear()
            info = host.render(None, here / 'qcscan', True, {}, '0000', 1, 1800, '55')
            assert records == [('qc_beauty', 0, [55]), ('qc_white', 0, [55])]
            records.clear()
            folder = here / 'review'
            info = run(folder, True)
            assert records[0] == ('warm', 0, [1]) and records[1] == ('white_init', 0, [1])
            assert info['workers'] == 2 and info['loop_peak'] == 0
            assert len(list((folder / 'raw').glob('*.png'))) == len(STILLS)
            assert (folder / 'raw/00055.png').read_bytes() not in [white, color]
            proof['review'] = info
            folder = here / 'film'
            info = run(folder, False, 603, 607)
            assert not info['complete'] and len(info['missing']) == 1795
            (folder / 'raw/00604.png').write_bytes(color[:-40])
            (folder / 'raw/00606.png').write_bytes(b'')
            records.clear()
            info = run(folder, False, 603, 607)
            assert info['resumed'] == 3
            assert sorted(f for t, w, j in records for f in j) == [604, 605, 605, 606]
            proof['segment_resume'] = [info['resumed'], info['requested']]
            info = run(folder, False, 1776, 1800)
            assert info['requested'] == 25
            records.clear()
            with patch.object(host, 'ram_gib', return_value=40):
                info = run(folder, False, 1776, 1800)
                assert info['resumed'] == 25 and info['workers'] == 3
                assert [j for _, _, j in records] == [[605]] * 3
            proof['reverse_resume'] = [info['resumed'], info['requested']]
            proof['three_way_pairs'] = len(json.loads((folder / 'probe.json').read_bytes())['pairs'])
            assert proof['three_way_pairs'] == 3
            (folder / 'probe_W0.png').write_bytes(white)
            try:
                host.probe_gate(folder, '0000', 3)
            except RuntimeError:
                proof['bad_probe_rejected'] = True
            else:
                raise AssertionError('Should block mismatched probes')
    print(json.dumps(proof, indent=2))
    return proof


if __name__ == '__main__':
    test()
