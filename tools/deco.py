"""Inventario local y entrega opcional de perfiles al Android autorizado."""
import argparse
import hashlib
import ipaddress
import json
from pathlib import Path
import re
import subprocess
import tempfile
import uuid

if __package__:
    from .check import ROOT, check
else:
    from check import ROOT, check

REFERENCE = ROOT / "boards/r329q-v8.1/reference.json"
PROPS = ["ro.product.board", "ro.board.platform", "ro.product.cpu.abilist",
         "ro.build.version.sdk", "ro.product.device"]
# Solo bibliotecas, módulos, mapas y configuraciones relacionados con la TV.
RULES = {
    "lib/hw": r"(?:audio\.primary|audio_policy|gralloc|hwcomposer|hdmi_cec|tv_input|power|lights)\.[\w.-]+\.so",
    "lib/egl": r"lib(?:GLES|EGL)[\w.-]*\.so",
    "lib": r"lib(?:mpp|vpu|rga|rk_vpuapi|OMX_Core|RkOMX_Resourcemanager|omxvpu_dec|omxvpu_enc)\.so",
    "lib/modules": r"(?:ssv[\w.-]*|vcodec_service|mali[\w.-]*|[89]\w+|bcmdhd|wlan)\.ko",
    "usr/keylayout": r"[\w.-]*(?:pwm|remote|ir-key|rk29-keypad)[\w.-]*\.kl",
    "etc": r"(?:audio_policy|audio_policy_configuration|media_codecs[\w.-]*|media_profiles_default)\.(?:conf|xml)",
    "etc/permissions": r"tv_core_hardware\.xml",
    "etc/firmware": r"ssv6x5x(?:-sw\.bin|-wifi\.cfg|\.cfg)",
}
IR = "/proc/device-tree/pwm@110b0030"
LAYOUT = '''for p in /dev/block/platform/*/by-name/*; do
  [ -L "$p" ] || continue
  n=$(basename "$(readlink -f "$p")")
  echo "$p $n $(cat /sys/class/block/$n/start) $(cat /sys/class/block/$n/size)"
done'''


def target(value):
    ip, sep, port = value.partition(":")
    addr = ipaddress.IPv4Address(ip)
    if not any(addr in ipaddress.ip_network(cidr)
               for cidr in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")):
        raise ValueError("Indicá la IP local del deco")
    port = int(port) if sep else 5555
    if not 1 <= port <= 65535:
        raise ValueError("Puerto inválido")
    return f"{addr}:{port}"


def adb(serial, *args):
    return subprocess.run(["adb", "-s", serial, *args], capture_output=True,
                          timeout=45, check=True).stdout


def shell(serial, cmd):
    return adb(serial, "shell", "-T", cmd).decode().strip()


def candidates(serial):
    rules = dict(RULES)
    for path, mask in RULES.items():
        if path.startswith("lib") and path != "lib/modules":
            rules[path.replace("lib", "lib64", 1)] = mask
    directories = {f"/{root}/{p}": mask for root in ("system", "vendor")
                   for p, mask in rules.items()}
    cmd = "for d in " + " ".join(directories) + (
        '; do if [ -d "$d" ]; then for f in "$d"/*; do '
        '[ -f "$f" ] && echo "$f"; done; fi; done; true')
    paths = set()
    for path in shell(serial, cmd).splitlines():
        directory, _, name = path.rpartition("/")
        if directory in directories and re.fullmatch(directories[directory], name, re.ASCII):
            paths.add(path)
    for name in shell(serial, f"ls {IR} 2>/dev/null || true").splitlines():
        if re.fullmatch(r"ir_key[0-9]{1,2}", name):
            for prop in ("key_table", "usercode"):
                paths.add(f"{IR}/{name}/rockchip,{prop}")
    return sorted(paths)


def capture(serial, folder):
    props = {k: shell(serial, "getprop " + k) for k in PROPS}
    props["kernel"] = shell(serial, "uname -r")
    props["compatible"] = shell(serial, "cat /proc/device-tree/compatible 2>/dev/null || true").strip("\0")
    props["mmcblk0_sectors"] = shell(serial, "cat /sys/block/mmcblk0/size 2>/dev/null || true")
    parts = {}
    for line in shell(serial, LAYOUT + "\ntrue").splitlines():
        fields = line.split()
        if len(fields) == 4 and fields[2].isdigit() and fields[3].isdigit():
            parts[fields[0]] = dict(block=fields[1], start=int(fields[2]), sectors=int(fields[3]))
    files, missing = {}, []
    for path in candidates(serial):
        out = folder / path[1:]
        out.parent.mkdir(parents=True, exist_ok=True)
        try:
            data = adb(serial, "shell", "-T", "cat " + path)
            if not data:
                raise ValueError("vacío")
        except (subprocess.CalledProcessError, ValueError):
            missing.append(path)
            continue
        out.write_bytes(data)
        files[path] = hashlib.sha256(data).hexdigest()
    return dict(properties=props, partitions=parts, sha256=files, unreadable=missing)


def compare(ref, current):
    delta = {}
    for section in ("properties", "partitions", "sha256"):
        before, after = ref[section], current[section]
        if not before or not after:
            delta[section] = "sin evidencia suficiente"
            continue
        for key in sorted(before.keys() | after.keys()):
            if key not in before:
                delta[key] = "adicional"
            elif key not in after:
                delta[key] = "ausente o ilegible"
            elif before[key] != after[key]:
                delta[key] = "diferente"
    for path in current["unreadable"] + ref["unreadable"]:
        delta[path] = "lectura incompleta"
    return delta


def save(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")


def deliver(serial, path):
    check(path)
    app = "org.decolibre.home"
    if not shell(serial, "pm path " + app).startswith("package:"):
        raise ValueError("Falta DecoLibre. No se instaló ninguna app.")
    dest = "/sdcard/Download/decolibre-" + uuid.uuid4().hex[:10] + ".json"
    adb(serial, "push", str(path.resolve()), dest)
    if adb(serial, "shell", "-T", "cat " + dest) != path.read_bytes():
        raise ValueError("La copia no coincide")
    print("Perfil verificado en", dest)
    print("Elegí Interfaz → Importar JSON desde archivo → Descargas en DecoLibre.")


def verify_mounts(mounts, devices):
    board = json.loads((REFERENCE.parent / "board.json").read_text())
    controller = board["emmc"]
    if len(devices.splitlines()) != 1 or f"/{controller}/" not in devices or not devices.startswith("MMC "):
        raise ValueError("No se pudo confirmar una única memoria MMC en el controlador esperado")
    mounted = {}
    for line in mounts.splitlines():
        fields = line.split()
        if len(fields) >= 4:
            mounted[fields[1]] = fields[0]
    for point, name in {"/system": "system", "/data": "userdata", "/cache": "cache"}.items():
        if mounted.get(point) != f"/dev/block/platform/{controller}/by-name/{name}":
            raise ValueError(f"Origen no confirmado para {point}")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("equipo", type=target, help="IP privada o IP:puerto ya autorizado")
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--montajes", action="store_true", help="Comprobar los montajes del diseño original")
    mode.add_argument("--perfil", type=Path, help="En vez de extraer, enviar un perfil a Descargas")
    args = cli.parse_args()
    serial = args.equipo
    if adb(serial, "get-state").strip() != b"device":
        raise ValueError("Se necesita una conexión ADB autorizada")
    if args.montajes:
        devices = shell(serial, 'for d in /sys/block/mmcblk*; do '
                        'if [ -f "$d/device/type" ]; then '
                        'echo "$(cat "$d/device/type") $(readlink -f "$d/device")"; fi; done')
        verify_mounts(shell(serial, "cat /proc/mounts"), devices)
        print("system, data y cache sobre eMMC. No se detectó una segunda tarjeta MMC/SD.")
        print("El resultado no identifica el origen del cargador ni la versión instalada.")
        return
    if args.perfil:
        deliver(serial, args.perfil)
        return
    root = ROOT / "local"
    root.mkdir(exist_ok=True, mode=0o700)
    folder = Path(tempfile.mkdtemp(dir=root, prefix="deco-"))
    print("Carpeta privada", folder, flush=True)
    current = capture(serial, folder)
    save(folder / "inventory.json", current)
    print(len(current["sha256"]), "archivos y", len(current["partitions"]), "particiones")
    if not REFERENCE.exists():
        raise ValueError("Falta la referencia para comparar")
    delta = compare(json.loads(REFERENCE.read_text()), current)
    save(folder / "differences.json", delta)
    print(f"{len(delta)} diferencias o lecturas incompletas" if delta else
          "Coinciden los datos observados. Esto no valida el arranque ni la certificación.")
    return 2 if delta else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"Operación incompleta — revisá adb devices y los archivos locales. {exc}")
