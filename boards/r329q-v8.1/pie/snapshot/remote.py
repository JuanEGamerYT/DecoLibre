"""Import the nine R329Q V8.1 IR tables into a copy of the Pie SD DTB."""
import argparse
from pathlib import Path
import subprocess as sp
import tempfile


def read(file, node, key, fmt="x"):
    return sp.check_output(["fdtget", "-t", fmt, file, node, key], text=True).strip()


def adapt(stock, base, output):
    pwm = "/pwm@110b0030"
    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / "test.dtb"
        target.write_bytes(base.read_bytes())

        def put(node, key, value, fmt="x"):
            sp.run(["fdtput", "-t", fmt, target, node, key, *value.split()], check=True)
            if read(target, node, key, fmt) != value:
                raise ValueError(key)

        for node in ("/dwmmc@30020000", "/nandc@30030000"):
            if read(target, node, "status", "s") != "disabled":
                raise ValueError("El almacenamiento interno debe estar desactivado")
        if read(target, "/firmware/android/fstab/system", "fsmgr_flags", "s") != "wait,verify":
            raise ValueError("Se requiere verificación de system")
        read(target, "/display-subsystem", "decolibre,initial-unblank")
        if read(target, pwm, "pinctrl-0") != "35":
            raise ValueError("Revisar el pin PWM de la base SD")
        for key in ("reg", "clocks", "interrupts"):
            if read(stock, pwm, key) != read(target, pwm, key):
                raise ValueError(key)
        put("/ir-receiver", "status", "disabled", "s")
        for key in ("compatible", "pinctrl-names", "status"):
            put(pwm, key, read(stock, pwm, key, "s"), "s")
        for key in ("remote_pwm_id", "handle_cpu_id"):
            put(pwm, key, read(stock, pwm, key))
        put(pwm, "remote_support_psci", "0")
        nodes = sp.check_output(["fdtget", "-l", stock, pwm], text=True).split()
        pairs = 0
        for name in reversed(nodes):
            node = pwm + "/" + name
            sp.run(["fdtput", "-c", target, node], check=True)
            put(node, "rockchip,usercode", read(stock, node, "rockchip,usercode"))
            table = read(stock, node, "rockchip,key_table")
            if not table or len(table.split()) % 2:
                raise ValueError(node)
            put(node, "rockchip,key_table", table)
            pairs += len(table.split()) // 2
        if (len(nodes), pairs) != (9, 236):
            raise ValueError("Las tablas no coinciden con el perfil de referencia")
        with output.open("xb") as new:
            new.write(target.read_bytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("stock", "base", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    adapt(args.stock, args.base, args.output)
