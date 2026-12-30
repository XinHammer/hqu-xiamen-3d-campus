"""Build copyright-free Colab render bundle and optionally generate/update the Colab notebook."""
import argparse, ast, hashlib, json, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

CORE_PY = [
    'assemble_full_campus_v11.py',
    'assemble_full_campus_v126_showcase.py',
    'v11_layout.py',
    'v12_west.py',
    'v126_central_courts.py',
    'v126_site.py',
    'v126_cloud.py',
    'v126_finish.py',
    'v126_hud.py',
    'v126_metrics.py',
    'v126_scan.py',
]

DATA_FILES = [
    'polyhaven_manifest.json',
    'flight.npy',
    'v11_sites.npz',
]

WEB_DATA_FILES = [
    ('web/public/data/campus.json', 'campus.json'),
    ('web/public/data/plazas.json', 'plazas.json'),
    ('web/src/world/terrainGrid.ts', 'terrainGrid.ts'),
]

SCENE_NAMES = [
    'academic_labs_v4.blend',
    'admin_tower_v4.blend',
    'campus_grounds_v4.blend',
    'corridor_v4.blend',
    'library_v4.blend',
    'lin_plaza_v4.blend',
    'north_dorms_v4.blend',
    'phoenix_dorms_v4.blend',
    'south_gate_v4.blend',
    'sports_music_v4.blend',
    'teaching_cg_v4.blend',
    'wangyuanxing_v4.blend',
    'west_gate_v4.blend',
]


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def build_bundle(scenes_dir: Path, font_path: Path, output_zip: Path, include_full_campus: bool = False):
    files: dict[str, bytes] = {}
    for name in CORE_PY:
        raw = (HERE / name).read_bytes()
        compile(ast.parse(raw), name, 'exec')
        files[name] = raw

    files['v126_Noto_OFL.txt'] = (HERE / 'v126_Noto_OFL.txt').read_bytes()
    if not font_path.is_file():
        raise FileNotFoundError(f'Font file not found: {font_path}')
    files['NotoSansSC-VF.ttf'] = font_path.read_bytes()

    for name in DATA_FILES:
        files[name] = (HERE / 'data' / name).read_bytes()

    for rel, arcname in WEB_DATA_FILES:
        src = ROOT / rel
        if not src.is_file():
            raise FileNotFoundError(f'Missing required web data file: {src}')
        if arcname == 'campus.json' and include_full_campus:
            files[arcname] = src.read_bytes()
        else:
            files[arcname] = src.read_bytes()

    for jf in sorted((HERE / 'modules').glob('*_v4.json')):
        files[f'modules/{jf.name}'] = jf.read_bytes()

    for sname in SCENE_NAMES:
        sp = scenes_dir / sname
        if not sp.is_file():
            raise FileNotFoundError(f'Missing scene file: {sp}')
        files[f'scenes/{sname}'] = sp.read_bytes()

    # Safety assertions: strictly zero audio, zero private photos, 13 V4 scenes
    forbidden_ext = ('.mp3', '.m4a', '.wav', '.aac', '.ogg', '.mp4', '.mov', '.jpg', '.jpeg', '.png')
    assert not any(k.lower().endswith(forbidden_ext) for k in files), 'Forbidden media detected!'
    assert sum(k.endswith('_v4.blend') for k in files) == 13

    checks = {k: sha256_bytes(b) for k, b in files.items()}
    files['checksums.json'] = json.dumps(checks, indent=2, sort_keys=True).encode('utf8')

    output_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_zip, 'w') as z:
        for k, b in sorted(files.items()):
            zi = zipfile.ZipInfo(k, (2026, 12, 30, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, b, compresslevel=6)

    with zipfile.ZipFile(output_zip) as z:
        assert z.testzip() is None
        assert sorted(z.namelist()) == sorted(files)
        assert json.loads(z.read('checksums.json')) == checks
        for k, expected in checks.items():
            assert sha256_bytes(z.read(k)) == expected, k

    digest = sha256_bytes(output_zip.read_bytes())
    return digest, len(checks)


def write_notebook(notebook_path: Path, bundle_sha256: str, item_count: int):
    cells = []

    def add(src: str, kind: str = 'code'):
        text = src.strip().replace('@HASH@', bundle_sha256) + '\n'
        cell = {
            'cell_type': kind,
            'id': f'hqu-v126-{len(cells):02d}',
            'metadata': {},
            'source': text.splitlines(True),
        }
        if kind == 'code':
            compile(ast.parse(text), notebook_path.name, 'exec')
            cell['outputs'] = []
            cell['execution_count'] = None
        cells.append(cell)

    add("""
# 华侨大学厦门校区 1:1 3D 校园 · V12.6 Colab 云端渲染流水线（开源无版权音轨版）

> **Authors**: XinHammer（大锤） · Code: MIT · 3D Assets: CC BY-NC 4.0

请选用 **Google Colab NVIDIA GPU 运行时**（推荐 L4 或 T4 High-RAM），并从本仓库 **GitHub Releases** 获取配套无版权渲染资产包 **`hqu-v126-colab-bundle.zip`**（第 1 格已预填 `v12.6.0` 官方 `BUNDLE_URL` 自动拉取，也可改为自建地址或留空后交互上传）。

### 运行模式
- **`LOOKDEV_V126`**（默认）：渲染 16 帧关键时刻审片图（含 F1 白模、F55 暖金扫描线、南门、晴日主楼、683 米长廊、机电大楼、西门雨景、郑年锦图书馆、紫荆餐厅、F1220 中区 14 片四色球场、F1316 纯校内凤凰篮球场、凤凰苑泳池、田径场、蓝调主楼、F1800 闭环）。
- **`ONLY_FRAMES` 极速复验**：填 `"1316"` 或 `"1220,1316"` 即可单进程仅渲染指定帧并跳过探针，约 3–5 分钟出图。
- **`CINEMA_60S_16X9` 全片成片**：支持 `FRAME_START` / `FRAME_END` 分段断点续渲。集齐 1,800 帧后自动执行时序防闪门禁、首尾闭环校验，并压制 **1080p 30fps 60.000s 双版 H.264 成片**（带中文名牌版 + 纯净无字版）。

### 可选用户自带无版权配乐（BGM）
开源发行包**不包含任何第三方版权音频**。第 1 格中 `BGM_PATH` 留空时默认输出**纯净静音 60.000s MP4**；若需配乐，请将你拥有授权/CC0 无版权的音频文件（`.m4a` / `.mp3` / `.wav` / `.aac`）上传至 `/content/`，并填写 `BGM_PATH = "/content/your_royalty_free_bgm.m4a"`。
""", 'markdown')

    add("""
#@title 1 · 选择模式、核验无版权渲染资产包（可选自备 BGM）
MODE = "LOOKDEV_V126" #@param ["LOOKDEV_V126","CINEMA_60S_16X9"]
ONLY_FRAMES = "" #@param {type:"string"}
FRAME_START = 1 #@param {type:"integer"}
FRAME_END = 1800 #@param {type:"integer"}
assert 1 <= FRAME_START <= FRAME_END <= 1800
MOUNT_DRIVE = False #@param {type:"boolean"}
BUNDLE_URL = "https://github.com/XinHammer/hqu-xiamen-3d-campus/releases/download/v12.6.0/hqu-v126-colab-bundle.zip" #@param {type:"string"}
BGM_PATH = "" #@param {type:"string"}

import sys, os, json, zipfile, hashlib, shutil, subprocess, concurrent.futures, time
from pathlib import Path
from google.colab import files

assert MODE in ("LOOKDEV_V126", "CINEMA_60S_16X9")
BLENDER_ENGINE = "5.2.0"
BASE = Path("/content")
assert sys.platform == "linux" and BASE.is_dir() and Path("/dev/nvidia0").exists()
subprocess.run(["nvidia-smi", "-L"], check=True)

if MOUNT_DRIVE:
    from google.colab import drive
    drive.mount("/content/drive")

STORE = BASE / "drive/MyDrive" if MOUNT_DRIVE else BASE
archive = STORE / "hqu-v126-colab-bundle.zip"
expected = "@HASH@"

if not archive.is_file() or hashlib.sha256(archive.read_bytes()).hexdigest() != expected:
    if BUNDLE_URL.strip():
        import requests
        print("Downloading bundle from", BUNDLE_URL.strip())
        tmp = archive.with_suffix(".zip.part")
        with requests.get(BUNDLE_URL.strip(), stream=True, timeout=(30, 300)) as r:
            r.raise_for_status()
            with tmp.open("wb") as f:
                for chunk in r.iter_content(1024 * 1024):
                    f.write(chunk)
        tmp.replace(archive)
    else:
        upload = files.upload()
        assert len(upload) == 1
        raw = next(iter(upload.values()))
        assert hashlib.sha256(raw).hexdigest() == expected, "ZIP SHA-256 mismatch with this notebook"
        archive.write_bytes(raw)

assert hashlib.sha256(archive.read_bytes()).hexdigest() == expected, "Bundle checksum failed"
work = BASE / ("hqu_v126_" + expected[:16])
work.mkdir(exist_ok=True)
with zipfile.ZipFile(archive) as z:
    checks = json.loads(z.read("checksums.json"))
    assert sorted(z.namelist()) == sorted([*checks, "checksums.json"])
    assert sum(k.endswith("_v4.blend") for k in checks) == 13
    for k, v in checks.items():
        f = (work / k).resolve()
        assert work in f.parents
        raw = z.read(k)
        assert hashlib.sha256(raw).hexdigest() == v, k
        f.parent.mkdir(exist_ok=True, parents=True)
        f.write_bytes(raw)

if BGM_PATH.strip():
    bgm_check = Path(BGM_PATH.strip())
    assert bgm_check.is_file(), f"BGM_PATH not found: {bgm_check}"
    print("Optional user BGM enabled:", bgm_check)
else:
    print("BGM_PATH empty -> silent clean 60.000s MP4 output.")

out = STORE / "HQU_V12_6" / expected[:16] / BLENDER_ENGINE
out.mkdir(parents=True, exist_ok=True)
print(len(checks), "items SHA-256 verified ->", out)
""")

    add("""
#@title 2 · 安装 Blender 5.2.0、CJK 字体、FFmpeg 与几何依赖
import requests

def run(*args, **kwargs):
    return subprocess.run(list(map(str, args)), check=True, **kwargs)

def download(url, path, minimum=1024):
    if path.exists() and path.stat().st_size >= minimum:
        return
    tmp = path.with_suffix(path.suffix + ".part")
    for attempt in range(4):
        try:
            with requests.get(url, stream=True, timeout=(25, 180)) as r:
                r.raise_for_status()
                with tmp.open("wb") as f:
                    for chunk in r.iter_content(1024 * 1024):
                        f.write(chunk)
                size = tmp.stat().st_size
                if size < minimum or (
                    r.headers.get("Content-Length")
                    and not r.headers.get("Content-Encoding")
                    and size != int(r.headers["Content-Length"])
                ):
                    raise IOError("Incomplete download " + str(tmp))
                tmp.replace(path)
                return
        except (OSError, requests.RequestException):
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)

def install(version):
    series = version.rsplit(".", 1)[0]
    stem = "blender-" + version + "-linux-x64"
    binary = BASE / stem / "blender"
    if not binary.is_file():
        tar = BASE / (stem + ".tar.xz")
        download("https://download.blender.org/release/Blender" + series + "/" + tar.name, tar, 200_000_000)
        digest = hashlib.sha256()
        with tar.open("rb") as stream:
            for chunk in iter(lambda: stream.read(2 ** 20), b""):
                digest.update(chunk)
        if digest.hexdigest() != "96f6c181a30f4950607839dc84d42a354b250d8a0231b098b59b7bc69c351c48":
            tar.unlink()
            raise IOError("Blender archive checksum mismatch; please re-run cell.")
        run("tar", "-xf", tar, "-C", BASE)
    run(binary, "--version", stdout=subprocess.DEVNULL)
    return binary

run("apt-get", "-qq", "update")
run(
    "apt-get", "-qq", "install", "-y", "ffmpeg", "fonts-noto-cjk",
    "libxrender1", "libxi6", "libxkbcommon0", "libgl1", "libsm6",
    "libxxf86vm1", "libxfixes3", "libxrandr2"
)
binary = install(BLENDER_ENGINE)
run(sys.executable, "-m", "pip", "install", "--quiet", "shapely>=2.1.2", "pillow>=10", "fonttools>=4.45")
embedded = next(p for p in binary.parent.glob("*/python/bin/python3.*") if p.name.split(".")[-1].isdigit())
run(embedded, "-m", "ensurepip")
run(embedded, "-m", "pip", "install", "--quiet", "--no-deps", "shapely==2.1.2")
run(embedded, "-c", "import shapely; print(shapely.__version__)")
run(sys.executable, work / "v126_hud.py", cwd=work)
""")

    add("""
#@title 3 · 并行下载 Poly Haven CC0 4K EXR 与 2K PBR 材质
assets = work / "assets"
assets.mkdir(exist_ok=True)
manifest = json.loads((work / "polyhaven_manifest.json").read_text())
jobs = [(
    "https://dl.polyhaven.org/file/ph-assets/HDRIs/exr/4k/kloppenheim_06_puresky_4k.exr",
    assets / "golden.exr",
    10_000_000,
)]
for name in ("asphalt_02", "concrete_tiles_02", "red_brick_03", "leafy_grass", "bark_brown_02"):
    for channel, url in manifest["textures"][name].items():
        jobs.append((url, assets / (name + "_" + channel + ".jpg"), 10_000))
with concurrent.futures.ThreadPoolExecutor(6) as pool:
    list(pool.map(lambda args: download(*args), jobs))
for _, p, _ in jobs:
    with p.open("rb") as f:
        sig = f.read(4)
        assert sig.startswith(b'\\xff\\xd8') if p.suffix == ".jpg" else sig == b'v/1\\x01', p
print(len(jobs), "CC0 PBR textures ready")
""")

    add("""
#@title 4 · 封口 0444 母版、单路预热与自适应并发续渲
begin = time.monotonic()
run_env = dict(os.environ, ONLY_FRAMES=ONLY_FRAMES, HQU_BGM_PATH=BGM_PATH.strip())
run(sys.executable, work / "v126_cloud.py", binary, out, MODE, FRAME_START, FRAME_END, cwd=work, env=run_env)
print("Elapsed:", round((time.monotonic() - begin) / 60, 2), "min")
""")

    add("""
#@title 5 · 预览审片图、探针与交付文件下载
from IPython.display import Image, display
import ipywidgets as widgets

folder = out / MODE
print(folder)
state = json.loads((folder / "progress.json").read_text())
if state["probe_run"]:
    print(json.loads((folder / "probe.json").read_text()))
else:
    print("Targeted QC only:", state["only_frames"], "(probe skipped)")

def download_button(path, title):
    button = widgets.Button(description=title, layout=widgets.Layout(width="320px"))
    button.on_click(lambda event: files.download(str(path)))
    display(button)

if MODE == "LOOKDEV_V126":
    selected = state["only_frames"]
    suffix = "_" + "_".join(map(str, selected)) if selected else ""
    review = folder / f"HQU_V12_6_LOOKDEV_V126{suffix}.zip"
    frames = json.loads((folder / "stills.json").read_text())["frames"]
    if selected:
        assert set(frames) == set(map(str, selected))
    else:
        assert len(frames) == 16 and {"1", "55", "227", "1052", "1125", "1220", "1316", "1800"} <= frames.keys()
    with zipfile.ZipFile(review, "w") as z:
        for f, row in frames.items():
            print("F" + f, row["name"])
            for kind in ["raw", "labeled"]:
                p = folder / kind / f"{int(f):05}.png"
                assert hashlib.sha256(p.read_bytes()).hexdigest() == row[kind]
                z.write(p, p.relative_to(folder))
                display(Image(filename=str(p), width=960))
        items = [folder / "stills.json", folder / "progress.json"]
        if state["probe_run"]:
            items.append(folder / "probe.json")
            items.extend(folder / f"probe_W{i}.png" for i in range(state["workers"]))
        for p in items:
            z.write(p, p.name)
    download_button(review, f"Download {len(frames)} review frame pairs")
elif not state["complete"]:
    print("Completed range:", state["range"], "resumed:", state["resumed"], "remaining:", len(state["missing"]))
    download_button(folder / "progress.json", "Download progress.json")
else:
    info = json.loads((folder / "delivery.json").read_text())
    for name, digest in info["files"].items():
        print(name, digest)
        download_button(folder / name, name)
    for key in ("original", "encoded", "encoded_clean"):
        print(key, json.loads((folder / (key + ".json")).read_text()))
""")

    nb = {
        'nbformat': 4,
        'nbformat_minor': 5,
        'cells': cells,
        'metadata': {
            'accelerator': 'GPU',
            'kernelspec': {'name': 'python3', 'display_name': 'Python 3', 'language': 'python'},
        },
    }
    notebook_path.parent.mkdir(parents=True, exist_ok=True)
    notebook_path.write_bytes((json.dumps(nb, ensure_ascii=False, indent=1) + '\n').encode('utf8'))
    assert bundle_sha256 in notebook_path.read_text('utf8')
    print(f'Wrote {notebook_path} (bundle={bundle_sha256}, items={item_count})')


def main():
    ap = argparse.ArgumentParser(description='Package copyright-free V12.6 Colab render bundle.')
    ap.add_argument('--scenes-dir', type=Path, required=True, help='Directory containing the 13 *_v4.blend files')
    ap.add_argument('--font', type=Path, required=True, help='Path to SIL OFL NotoSansSC-VF.ttf')
    ap.add_argument('--output-zip', type=Path, required=True, help='Destination path for hqu-v126-colab-bundle.zip')
    ap.add_argument('--update-notebook', type=Path, default=None, help='Optional output path for Colab .ipynb')
    args = ap.parse_args()
    digest, count = build_bundle(args.scenes_dir, args.font, args.output_zip)
    print(f'Bundle ready: {args.output_zip} ({args.output_zip.stat().st_size} bytes, {count} items, sha256={digest})')
    if args.update_notebook is not None:
        write_notebook(args.update_notebook, digest, count)


if __name__ == '__main__':
    main()
