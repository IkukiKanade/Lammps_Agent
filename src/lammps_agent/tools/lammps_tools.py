import argparse
import math
import os
import random
import subprocess
import shutil

class PackmolRunner:
    def __init__(self, packmol_path="packmol.exe"):
        # Assuming packmol.exe is in the same directory as this script if not specified
        if packmol_path == "packmol.exe" and not shutil.which("packmol.exe"):
            script_dir = os.path.dirname(os.path.abspath(__file__))
            local_packmol = os.path.join(script_dir, "packmol.exe")
            if os.path.exists(local_packmol):
                packmol_path = local_packmol
        self.packmol_exe = packmol_path
        self.structures = []
        self.tolerance = 2.0
        self.file_type = "xyz"
        self.output_file = "packed.xyz"
        self.seed = -1

    def add_structure(self, filename, number, fixed=None, center=None, box=None, radius=None):
        """
        Add a structure to be packed.
        filename: path to pdb/xyz file of the molecule
        number: count
        constraints: dict of constraints (fixed, inside box, inside sphere, etc.)
        """
        struct = {
            "file": filename,
            "number": number,
            "instructions": []
        }
        
        if fixed:
            # fixed: [x, y, z, a, b, g]
            struct["instructions"].append(f"fixed {' '.join(map(str, fixed))}")
        
        if box:
            # box: [xmin, ymin, zmin, xmax, ymax, zmax]
            struct["instructions"].append(f"inside box {' '.join(map(str, box))}")
            
        if center:
             # center: check packmol docs, usually used with sphere or fixed center
             pass

        self.structures.append(struct)

    def write_input(self, input_filename="packmol.inp"):
        lines = []
        lines.append(f"tolerance {self.tolerance}")
        lines.append(f"filetype {self.file_type}")
        lines.append(f"output {self.output_file}")
        if self.seed != -1:
             lines.append(f"seed {self.seed}")
        lines.append("")
        
        for s in self.structures:
            lines.append(f"structure {s['file']}")
            lines.append(f"  number {s['number']}")
            for instr in s["instructions"]:
                lines.append(f"  {instr}")
            lines.append("end structure")
            lines.append("")
            
        with open(input_filename, "w") as f:
            f.write("\n".join(lines))
        return input_filename

    def run(self, input_filename="packmol.inp"):
        self.write_input(input_filename)
        if not os.path.exists(self.packmol_exe) and not shutil.which(self.packmol_exe):
             raise FileNotFoundError(f"Packmol executable not found: {self.packmol_exe}")
             
        # Packmol reads from stdin
        with open(input_filename, "r") as f:
            # On Windows, we might need to be careful with shell execution
            # But packmol usually takes input via redirection: packmol < input.inp
            try:
                result = subprocess.run(
                    [self.packmol_exe], 
                    stdin=f, 
                    capture_output=True, 
                    text=True, 
                    check=True
                )
                print(result.stdout)
            except subprocess.CalledProcessError as e:
                print("Packmol execution failed:")
                print(e.stdout)
                print(e.stderr)
                raise e

class LammpsDataWriter:
    def __init__(self, atom_style="full"):
        self.atom_style = atom_style
        self.xlo = 0.0
        self.xhi = 10.0
        self.ylo = 0.0
        self.yhi = 10.0
        self.zlo = 0.0
        self.zhi = 10.0
        self.masses = {}
        self.atoms = []
        self.bonds = []
        self.atom_types_used = set()
        self.bond_types_used = set()
        self.next_atom_id = 1
        self.next_bond_id = 1

    def set_box(self, xlo, xhi, ylo, yhi, zlo, zhi):
        self.xlo, self.xhi = float(xlo), float(xhi)
        self.ylo, self.yhi = float(ylo), float(yhi)
        self.zlo, self.zhi = float(zlo), float(zhi)

    def set_mass(self, atom_type, mass):
        self.masses[int(atom_type)] = float(mass)

    def add_atom(self, mol_id, atom_type, q, x, y, z):
        aid = self.next_atom_id
        self.next_atom_id += 1
        self.atoms.append((aid, int(mol_id), int(atom_type), float(q), float(x), float(y), float(z)))
        self.atom_types_used.add(int(atom_type))
        return aid

    def add_bond(self, bond_type, a1, a2):
        bid = self.next_bond_id
        self.next_bond_id += 1
        self.bonds.append((bid, int(bond_type), int(a1), int(a2)))
        self.bond_types_used.add(int(bond_type))
        return bid

    def add_chain_random_walk(self, n_beads, bond_length, mol_id, atom_type=1, q=0.0, seed=None):
        if seed is not None:
            rng = random.Random(seed)
        else:
            rng = random
        
        max_retries = 100
        # Try to place first bead without overlap (simple check against existing atoms)
        # Note: For efficiency in dense systems, a grid-based neighbor list is needed.
        # Here we use a simple naive check suitable for dilute systems.
        
        def check_overlap(x, y, z, existing_atoms, threshold=0.8):
            for a in existing_atoms:
                # a format: (aid, mid, at, q, x, y, z) or (aid, mid, at, x, y, z)
                # Let's standardize read
                ax, ay, az = a[-3], a[-2], a[-1]
                dx = x - ax
                dy = y - ay
                dz = z - az
                # Minimum Image Convention for distance check
                lx = self.xhi - self.xlo
                ly = self.yhi - self.ylo
                lz = self.zhi - self.zlo
                dx = dx - lx * round(dx / lx) if lx > 0 else dx
                dy = dy - ly * round(dy / ly) if ly > 0 else dy
                dz = dz - lz * round(dz / lz) if lz > 0 else dz
                if (dx*dx + dy*dy + dz*dz) < (threshold * threshold):
                    return True
            return False

        # Place first bead
        for _ in range(max_retries):
            x = rng.uniform(self.xlo, self.xhi)
            y = rng.uniform(self.ylo, self.yhi)
            z = rng.uniform(self.zlo, self.zhi)
            if not check_overlap(x, y, z, self.atoms, threshold=0.8*bond_length):
                break
        else:
            # If failed, just place it anyway to avoid crash, let minimize handle it
            pass

        prev_atom_id = self.add_atom(mol_id, atom_type, q, x, y, z)
        
        # Grow chain
        for i in range(1, int(n_beads)):
            for _ in range(max_retries):
                theta = rng.uniform(0.0, 2.0 * math.pi)
                phi = math.acos(rng.uniform(-1.0, 1.0))
                dx = bond_length * math.sin(phi) * math.cos(theta)
                dy = bond_length * math.sin(phi) * math.sin(theta)
                dz = bond_length * math.cos(phi)
                nx = x + dx
                ny = y + dy
                nz = z + dz
                
                # Wrap
                # Note: Removed PBC wrapping to preserve chain topology (continuity).
                # LAMMPS handles unwrapped coordinates correctly or user can use 'image flags'.
                # For random walk generation, it's safer to not wrap.
                final_x, final_y, final_z = nx, ny, nz
                
                if not check_overlap(final_x, final_y, final_z, self.atoms, threshold=0.8*bond_length):
                    x, y, z = nx, ny, nz
                    break
            else:
                # If stuck, just step anyway
                x = x + dx
                y = y + dy
                z = z + dz
                final_x, final_y, final_z = x, y, z
            
            aid = self.add_atom(mol_id, atom_type, q, final_x, final_y, final_z)
            self.add_bond(1, prev_atom_id, aid)
            prev_atom_id = aid

    def _validate(self):
        atom_ids = {a[0] for a in self.atoms}
        for b in self.bonds:
            if b[2] not in atom_ids or b[3] not in atom_ids:
                raise ValueError("Bond refers to non-existent atom")
        if self.atom_style not in ("full", "molecular"):
            raise ValueError("Unsupported atom_style")
        if not self.masses and self.atom_types_used:
            for t in sorted(self.atom_types_used):
                self.masses[t] = 1.0

    def write(self, filename):
        self._validate()
        atoms_count = len(self.atoms)
        bonds_count = len(self.bonds)
        atom_types = max(self.atom_types_used) if self.atom_types_used else 0
        bond_types = max(self.bond_types_used) if self.bond_types_used else 0
        lines = []
        lines.append(f"LAMMPS data file generated by lammps_tools.py")
        lines.append("")
        lines.append(f"{atoms_count} atoms")
        lines.append(f"{bonds_count} bonds")
        lines.append(f"{atom_types} atom types")
        lines.append(f"{bond_types} bond types")
        lines.append("")
        lines.append(f"{self.xlo} {self.xhi} xlo xhi")
        lines.append(f"{self.ylo} {self.yhi} ylo yhi")
        lines.append(f"{self.zlo} {self.zhi} zlo zhi")
        lines.append("")
        lines.append("Masses")
        lines.append("")
        for t in sorted(self.masses.keys()):
            lines.append(f"{t} {self.masses[t]}")
        lines.append("")
        lines.append("Atoms")
        lines.append("")
        if self.atom_style == "full":
            for a in self.atoms:
                aid, mid, at, q, x, y, z = a
                lines.append(f"{aid} {mid} {at} {q} {x} {y} {z}")
        else:
            for a in self.atoms:
                aid, mid, at, q, x, y, z = a
                lines.append(f"{aid} {mid} {at} {x} {y} {z}")
        if bonds_count > 0:
            lines.append("")
            lines.append("Bonds")
            lines.append("")
            for b in self.bonds:
                bid, bt, a1, a2 = b
                lines.append(f"{bid} {bt} {a1} {a2}")
        with open(filename, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

class LammpsInputWriter:
    def __init__(self):
        self.lines = []
        self.variables = {}

    def add_comment(self, text):
        self.lines.append(f"# {text}")

    def add_command(self, cmd):
        self.lines.append(cmd)
        
    def add_variable(self, name, value):
        self.variables[name] = value
        self.lines.append(f"variable {name} equal {value}")

    def init_section(self, style="full", units="real"):
        self.add_comment("--- 1. Initialization ---")
        self.add_command(f"units           {units}")
        self.add_command("dimension       3")
        self.add_command("boundary        p p p")
        self.add_command(f"atom_style      {style}")
        self.lines.append("")

    def setup_section(self, data_file, ff_type="opls"):
        self.add_comment("--- 2. System Setup & Force Field ---")
        self.add_command(f"read_data       {data_file}")
        
        if ff_type.lower() == "opls" or ff_type.lower() == "full":
            self.add_command("pair_style      lj/cut/coul/long 10.0")
            self.add_command("kspace_style    pppm 1.0e-4")
            self.add_command("bond_style      harmonic")
            # self.add_command("angle_style     harmonic") # Disabled: Data file has no angles
            # self.add_command("dihedral_style  opls")     # Disabled: Data file has no dihedrals
            self.add_command("special_bonds   lj/coul 0.0 0.0 0.5")
            self.add_comment("Note: Coefficients must be set here or in data file for OPLS!")
            self.add_comment("pair_coeff      * * 0.0 0.0")
            self.add_comment("bond_coeff      * 0.0 0.0")
            self.add_comment("angle_coeff     * 0.0 0.0")
            self.add_comment("dihedral_coeff  * 0.0 0.0 0.0 0.0")
        elif ff_type.lower() == "lj" or ff_type.lower() == "cg":
            self.add_command("pair_style      lj/cut 2.5")
            self.add_command("pair_coeff      * * 1.0 1.0 2.5")
            self.add_command("bond_style      fene")
            self.add_command("bond_coeff      * 30.0 1.5 1.0 1.0")
            self.add_command("special_bonds   lj 0.0 1.0 1.0")
        self.lines.append("")

    def minimize_section(self):
        self.add_comment("--- 3. Energy Minimization ---")
        self.add_command("thermo          100")
        self.add_command("minimize        1.0e-4 1.0e-6 1000 10000")
        self.lines.append("")

    def equilibrate_section(self, temp=300.0, press=1.0, steps=50000):
        self.add_comment("--- 4. Equilibration (NVT + NPT) ---")
        self.add_command("reset_timestep  0")
        self.add_command("timestep        1.0")
        self.add_command(f"velocity        all create {temp} 12345 dist gaussian")
        self.add_command(f"fix             1 all npt temp {temp} {temp} 100.0 iso {press} {press} 1000.0")
        self.add_command(f"run             {steps}")
        self.add_command("unfix           1")
        self.lines.append("")

    def production_section(self, temp=300.0, press=1.0, run_steps=1000000, dump_freq=5000):
        self.add_comment("--- 5. Production Run ---")
        self.add_command(f"fix             prod all npt temp {temp} {temp} 100.0 iso {press} {press} 1000.0")
        self.add_command("thermo_style    custom step temp press vol density")
        self.add_command("thermo          1000")
        self.add_command(f"dump            1 all custom {dump_freq} dump.lammpstrj id mol type x y z ix iy iz")
        self.add_command(f"run             {run_steps}")
        self.add_command("write_data      final.data")
        self.lines.append("")

    def write(self, filename):
        with open(filename, "w", encoding="utf-8") as f:
            f.write("\n".join(self.lines) + "\n")

def run_cli():
    p = argparse.ArgumentParser()
    subparsers = p.add_subparsers(dest="command")

    # Data generation command
    p_data = subparsers.add_parser("data", help="Generate LAMMPS data file")
    p_data.add_argument("--model", default="cg_poly")
    p_data.add_argument("--chains", type=int, default=10)
    p_data.add_argument("--beads-per-chain", type=int, default=50)
    p_data.add_argument("--bond-length", type=float, default=1.0)
    p_data.add_argument("--box", nargs=3, type=float, default=[60.0, 60.0, 60.0])
    p_data.add_argument("--atom-style", choices=["full", "molecular"], default="full")
    p_data.add_argument("--mass", type=float, default=1.0)
    p_data.add_argument("--atom-type", type=int, default=1)
    p_data.add_argument("--out", default="system.data")
    p_data.add_argument("--seed", type=int, default=None)

    # Input generation command
    p_in = subparsers.add_parser("input", help="Generate LAMMPS input script")
    p_in.add_argument("--data-file", required=True)
    p_in.add_argument("--ff", choices=["opls", "lj"], default="opls")
    p_in.add_argument("--temp", type=float, default=300.0)
    p_in.add_argument("--press", type=float, default=1.0)
    p_in.add_argument("--run-steps", type=int, default=100000)
    p_in.add_argument("--out", default="run.in")

    args = p.parse_args()

    if args.command == "data":
        w = LammpsDataWriter(atom_style=args.atom_style)
        w.set_box(0.0, args.box[0], 0.0, args.box[1], 0.0, args.box[2])
        w.set_mass(args.atom_type, args.mass)
        rng = random.Random(args.seed) if args.seed is not None else random
        for mol_id in range(1, args.chains + 1):
            s = rng.randrange(0, 2**31 - 1)
            w.add_chain_random_walk(args.beads_per_chain, args.bond_length, mol_id, atom_type=args.atom_type, q=0.0, seed=s)
        w.write(args.out)
        print(f"atoms={len(w.atoms)} bonds={len(w.bonds)} out={os.path.abspath(args.out)}")
    
    elif args.command == "input":
        iw = LammpsInputWriter()
        style = "full" if args.ff == "opls" else "molecular"
        units = "real" if args.ff == "opls" else "lj"
        iw.init_section(style=style, units=units)
        iw.setup_section(args.data_file, ff_type=args.ff)
        iw.minimize_section()
        iw.equilibrate_section(temp=args.temp, press=args.press)
        iw.production_section(temp=args.temp, press=args.press, run_steps=args.run_steps)
        iw.write(args.out)
        print(f"Input script generated: {os.path.abspath(args.out)}")
    
    else:
        p.print_help()

if __name__ == "__main__":
    run_cli()
