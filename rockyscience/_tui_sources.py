"""Integrity checks before the public terminal discovers its bundled adapters.

This checks a trusted source installation. It does not sandbox Python itself.
"""
from hashlib import sha256
from importlib.machinery import all_suffixes
import os
from pathlib import Path
from stat import S_ISDIR, S_ISREG

_FILES = {
    "reader.py": "4fd02c4d4fdab3d8d18f5feccaa96bf2630c07b7ed47df96ac1064a78491c1fb",
    "bm25_bound.py": "7847dab4a14c2fe3fa414f62279544e2adb3880a188c29199c8ece2ca7d55ea1",
    "observability/feedback.py": "c51aa48bff49cbdd12f55faad1ca739d65e42bae67f25e8017a6dca3b497c65e",
    "proof_lab.py": "94ffa1b0417c6ce0bd28374e5e3cdc19ae2edeae47f044d3c4ae8896ac830692",
    "terminal.py": "5a3715dc614233236d4ab7538cf15dd7d858ff72f6fb5ff8b7f1edff168a0e99",
    "policy.py": "500c447fb9da56e158685fc8f6f097dc0b0780ef77d3f562c0905a1bdb4fcfa8",
    "observability/dynamics.py": "ef5bbabd04da8417a471e496343327e8d38e8cf8ab95fc18411cd672b2a3c3ba",
    "observability/birefringence.py": "d6d654b9df259dae62de031debc99055dce9e8962e857b53a1b921fffe7310d8",
    "observability/impedance.py": "34efd2e0d3ab2b6ba77ce620e3efb33106b0259ce0787786ee06bd69ff0c6b11",
    "observability/manybody.py": "3ea6529be593948395af5156806e2911e2a8514950b438546e127275a49521c8",
    "observability/clock.py": "ef79977d9890f8b082a705a21a94ffd7e3a752d153eea85830cab81865875b86",
    "observability/photometry.py": "427d82caaff72155aedba9f866a19349a3ced76aca35227308b2c64d84596ab3",
    "observability/transport.py": "cb56b0719c69241527e1b2028719a96f93fd27c09c320457998cf369cb9b714a",
    "observability/relaxation.py": "407896d22739305899f81657063ee684dea091aeb112ea818edf5175e634d494",
    "uncertainty.py": "ec6a76948d393b043467b7de68a1edfb57b4580de9922aa52ccce9d09573c77f",
    "observability/__init__.py": "07b9e7bca926b41bb38feccf83b6b91c60b415a5facb47ba1db4fc0c74100bc4",
    "observability/catalogue.json": "06bf605dfe763ed0f4fc387dcbd3d14e0369609ed44d84e838364ece9ddfa119",
    "observability/elastic.py": "44763c48ed93f5eaf0bb9edbd00c05a12b1454670743630b96e473867da7eb47",
    "observability/interferometry.py": "85d8300f0781839f006c8e5e460551249d587aa7160bd2a673964593b47b2ba7",
    "observability/lattice.py": "0bfa131b9e2c472488d18e9cc857a5b0ec2da888741eb80f92f886371ce8bc23",
    "observability/polar.py": "d7609e8d16f000d537dc2cc62d51aa44b725c81cb109691633fe0e5a4e2106c2",
    "observability/radio_demo.py": "821a1b35258d80425e1bd69fa2bfcca42c03028d621bd980945600e3b75f3b5a",
    "diffractionlab/__init__.py": "def95b2f721693277a6b6095e6e7dfaf0e365b6274ab0c91877cf959d4473f25",
    "diffractionlab/__main__.py": "a2a59d9b755debf4d8003682ab77a3a176567c3f11f697d521aa780cb700eaca",
    "diffractionlab/camera.py": "0f2e7822945dbc3ccc6a77f28002b0509554bfbeb972cbeb0ac05be020f0fcd9",
    "diffractionlab/preview.py": "be2f493710ea8c8dad59b3086cf6f09ea08aedf98dfe08a09ccd3b25a6363ab6",
    "magnetlab/__init__.py": "6880de5dd2712cf25666eae665969bc771538e776997c3ef7e13402d069cf687",
    "magnetlab/__main__.py": "28c909ad9168cdf1fdabcb94cd386005f47343fe61391198bf90ef06af9c45df",
    "magnetlab/model.py": "46b0f144c691ac452e05c9c402a770c77ee0238c694285da4bde60e5bfaeb7fd",
    "magnetlab/policies.py": "41ac5883fdddaf60493ce6d79289bf4dc43763c0aaf09f361aa583fe64482102",
    "rig_lab.py": "7cff58775938c92df08b5ef260fa22672f072a71cfce6f5d451c008b1e8e270e",
    "force_lab.py": "ac1a6cb5a7c001609ff08e025146b7f67650e035dd0af4ea5ef7d6df8fc24d5e",
    "labs.py": "36835d2031cb24fd3e7783f94a5b9be64262916e06ba0c4020f8cb1c0a77ea2b",
    "planner.py": "f0fa8bff52ad688f1d41a1cb3823cdd459153f02eba17573dd944efa2e7b5a36",
    "source_lab.py": "37fdaa877ebab3109969c29c7b8222a7ae26a145b4ed6def1dc380e05851efe8",
    "demos.json": "02f477540bd8217934f9f0cc05dc22bd6a4e278e3b13b8a1c1e85a447359d0a0",
    "packs/chemistry_mlff/instrument.py": "b28e1ac408c221f58166668c78a3e0efe407b12bed258c666b60c9fa545fe4e6",
    "packs/chemistry_mlff/kernels_chem.c": "465f4c050df250bc77405b12dc662cb14f591f69b06b94dd221d18bd572165f7",
    "packs/chemistry_mlff/pack.toml": "42d2a53283f820efaaeb92a99bfebaa0c784d90f48f001ef7bea3a0772c5dd1f",
    "packs/chemistry_mlff/response.py": "2dcb0e9147eaf72c9957eb7d436724b5a229194971146d7a2dbd6744b77fd39b",
    "packs/math_lean/DEMO-LEAN-01.lean": "9e10c6f0075af7279bc5555d1949bd1d5e05ae49bffb9d9257b01200fc0a9b19",
    "packs/math_lean/MX01.lean": "02d6222d98baa9d9f521973e9c9ba8a66911cb72f203e9de6bc7530a5ec76e62",
    "packs/math_lean/MX02.lean": "88b5d04b9a1bb4346b3e7ff07ebc551aff9abd55acbcf3816000a8aa8a9e4625",
    "packs/math_lean/MX03.lean": "38610d3f101a697cd94438c8873d2e4cfd37106d66621bb93208360de380c1c0",
    "packs/math_lean/MX04.lean": "5394b82ff5d1ca52c694536bff6f0f1e889865a9752223eda0c1699039b8fe27",
    "packs/math_lean/MX05.lean": "32e3dd95166e0623ad50b66dc57615939b9e63b522e9e321dc0e9aa26c36c268",
    "packs/math_lean/MX06.lean": "1aec405aa2745da3eee2601e843d610fe77beaed3500ebd352eed5dd69b0206d",
    "packs/math_lean/init.sha256": "3f8a8ab9c6dadf775bd3f52d7c8dc0effeabf8d18c6f0c6f076851edc50a61c9",
    "packs/math_lean/instrument.py": "cb163e714b84c88e9c983e1dc33eb3690e947863a233feaaf4d72bb4c0423af2",
    "packs/math_lean/lean.sb": "8793c87d21f66dcfb062f2fc2ee5af103d8c0d9867e8968b3d5c54755ca046fd",
    "packs/math_lean/lean_core.py": "3cb8c9b931353e4f59e2cb8b1f8df3af26d3588083b5b4a8e6ede728128bacf9",
    "packs/math_lean/pack.toml": "d61ec03637bab9d2b6138fe29b1ea7c02b166b608dcea55a796185c6b21ad13e",
    "packs/math_lean/theorems.json": "7c70adeba660310e72d1ea15a4c6b348aee3b38e063ef10d7ac7f6fd01a52b95",
    "packs/physics_sim/instrument.py": "e402e33e40721dad48d587686ec7729db6677258e93d61e74ac6051f8752dff9",
    "packs/physics_sim/kernels.c": "d5005476e5751922799c3c027d7f5b0cd0c13e4b92f97373e02865e4b94d372b",
    "packs/physics_sim/pack.toml": "c6ee8dd39b1a9a206a30ed3b6af294ac2df3238e29bb2862aed360f465b0dced",
    "packs/social_evidence/instrument.py": "432977644cc7284f633d3a0351bf6698de3f79251f24f88f60988524f0e8eb6a",
    "packs/social_evidence/pack.toml": "a6bd48ca9b1b2d37c6c97ba0cee22c57c5e705ee1dcdad1a4f5b2d4a46d2abd9",
    "forward/__init__.py": "d165b23b405c8fddc58e979f57a6a981ac77e27a00b57bf721842b07483f8c79",
    "forward/flow.py": "2be2cb8f4afe14184696214c21ce0af2337e8c34cb2c8dcc084ddcb64194e07d",
    "forward/independent.py": "8bfacff7006f7bd804e08b30a2dfd4a5c96c1c8766042d8b67d5eb8be4f5a233",
    "forward/instrument.py": "50a39fb449db258c424aea35763237a3ed719dd496edfec8a93bf76ee38e05e4",
    "forward/laboratory.py": "2aed5722c016ae52bcc7fd1e975b4634bf0f00af2bbfc04b6715bd1aecca9034",
    "forward/optical.py": "85bf702f4de84f2724000f9ad737919f6bc4b35ef140d1b872f7db0f34cb05f4",
    "forward/rig.py": "1855f875ad8e249733fdabb957eacbad31b31b32b79ad2c1b0406398f55d61af",
    "forward/ring.py": "085ffdb841ab1c875b5c05fd0782696f8914955eaed82b814f543d553504daa8",
    "forward/spin.py": "ef09084274e548579b7f0b8066294a1af4e20ea014be28f00a5ddab7f513bdf9",
    "forward/thermal.py": "6b0a9361c650026d8a10267c3bc9abd047cfeab922e0a0d000dc69ca2be0b380",
    "forward/topology.py": "4915a2e23f72afaf3d8286e81ef0c32fcef6122d8c6c2ec12ea16948e921ccd7",
    "forward/wave.py": "765a0b20fca570110f230d4d0101ff184293dc3cc54e019d7ea2c56641a5ea95",
}


def _expect(path, kind):
    mode = path.lstat().st_mode
    if not kind(mode) or (os.name == "posix" and mode & 0o002):
        raise RuntimeError("Unsafe terminal source type or permissions.")


def check_sources():
    """Only the four published manifests can drive dynamic pack discovery."""
    root = Path(__file__).resolve().parent
    _expect(root, S_ISDIR)
    expected = set(map(Path, _FILES))
    directories = {p for path in expected for p in path.parents if p != Path(".")}
    # Shared checkout groups and regular editor files are supported. Only
    # executable alternatives to the expected names and pack routes matter.
    for directory in sorted(directories, key=lambda d: len(d.parts)):
        _expect(root / directory, S_ISDIR)
    for directory in directories | {Path(".")}:
        modules = {p.stem for p in expected if p.parent == directory and p.suffix == ".py"}
        modules.update(p.name for p in directories if p.parent == directory)
        if directory != Path("."):
            modules.add("__init__")
        for name in modules:
            for suffix in ("", *all_suffixes()):
                candidate = directory / (name + suffix)
                if candidate not in expected | directories and os.path.lexists(root / candidate):
                    raise RuntimeError("Unexpected module in terminal instrument directory.")
    packs = root / "packs"
    if os.path.lexists(packs / "pack.toml"):
        raise RuntimeError("Unexpected pack manifest.")
    for item in packs.iterdir():
        if item.is_symlink() or (item.is_dir() and item.relative_to(root) not in directories
                                and os.path.lexists(item / "pack.toml")):
            raise RuntimeError("Unexpected pack path.")
    for path, digest in _FILES.items():
        source = root / path
        _expect(source, S_ISREG)
        with source.open("rb") as stream:
            raw = stream.read(1_048_577)
        if len(raw) > 1_048_576 or sha256(raw).hexdigest() != digest:
            raise RuntimeError("Unexpected terminal source bytes.")
