import os
import sys
import subprocess
import threading
import zipfile
import shutil
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import argparse

class BakCompressorApp:
    def __init__(self, root=None):
        self.root = root
        self.stop_requested = False
        self.process_thread = None
        
        # GUI Variables (initialized even in CLI to avoid errors if logic refers to them)
        self.in_dir = tk.StringVar() if root else None
        self.out_dir = tk.StringVar() if root else None
        self.compress_refs = tk.BooleanVar(value=True) if root else None
        self.file_ext_var = tk.StringVar(value=".bak") if root else None
        self.max_size_var = tk.StringVar(value="5") if root else None
        self.status_var = tk.StringVar(value="Ready") if root else None
        self.progress_var = tk.DoubleVar() if root else None
        self.dec_status_var = tk.StringVar(value="Ready") if root else None
        self.dec_progress_var = tk.DoubleVar() if root else None
        self.patch_file = tk.StringVar() if root else None
        self.ref_file = tk.StringVar() if root else None
        self.dec_out_dir = tk.StringVar() if root else None

        if root:
            self.root.title("BAK Differential Compressor (hdiffz)")
            self.root.geometry("600x500")
            self.notebook = ttk.Notebook(root)
            self.notebook.pack(expand=True, fill='both', padx=10, pady=10)
            self.setup_compress_tab()
            self.setup_decompress_tab()

    def log(self, msg, is_error=False, is_dec=False):
        if self.root:
            target_var = self.dec_status_var if is_dec else self.status_var
            self.root.after(0, lambda: target_var.set(msg))
            if is_error:
                self.root.after(0, lambda: messagebox.showerror("Error", msg))
        else:
            prefix = "[ERROR] " if is_error else "[INFO] "
            print(f"{prefix}{msg}")

    def set_progress(self, val, is_dec=False):
        if self.root:
            target_var = self.dec_progress_var if is_dec else self.progress_var
            self.root.after(0, lambda: target_var.set(val))

    def setup_compress_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Compression")

        # Input Folder
        ttk.Label(tab, text="Input Folder:").grid(row=0, column=0, sticky='w', padx=5, pady=5)
        ttk.Entry(tab, textvariable=self.in_dir).grid(row=0, column=1, sticky='ew', padx=5, pady=5)
        ttk.Button(tab, text="Browse", command=lambda: self.browse_dir(self.in_dir)).grid(row=0, column=2, padx=5, pady=5)

        # Output Folder
        ttk.Label(tab, text="Output Folder:").grid(row=1, column=0, sticky='w', padx=5, pady=5)
        ttk.Entry(tab, textvariable=self.out_dir).grid(row=1, column=1, sticky='ew', padx=5, pady=5)
        ttk.Button(tab, text="Browse", command=lambda: self.browse_dir(self.out_dir)).grid(row=1, column=2, padx=5, pady=5)

        # Checkbox and Custom Settings
        settings_frame = ttk.Frame(tab)
        settings_frame.grid(row=2, column=0, columnspan=3, sticky='w', padx=5, pady=5)
        
        ttk.Checkbutton(settings_frame, text="Zip Reference Files", variable=self.compress_refs).pack(side='left', padx=5)

        ttk.Label(settings_frame, text="Extension:").pack(side='left', padx=5)
        ttk.Entry(settings_frame, textvariable=self.file_ext_var, width=10).pack(side='left', padx=5)

        ttk.Label(settings_frame, text="Max Size (MB):").pack(side='left', padx=5)
        ttk.Entry(settings_frame, textvariable=self.max_size_var, width=10).pack(side='left', padx=5)

        # Progress
        self.progress_bar = ttk.Progressbar(tab, variable=self.progress_var, maximum=100)
        self.progress_bar.grid(row=3, column=0, columnspan=3, sticky='ew', padx=5, pady=10)

        ttk.Label(tab, textvariable=self.status_var).grid(row=4, column=0, columnspan=3, sticky='w', padx=5)

        # Buttons
        btn_frame = ttk.Frame(tab)
        btn_frame.grid(row=5, column=0, columnspan=3, pady=10)
        self.start_btn = ttk.Button(btn_frame, text="Start", command=self.start_compression)
        self.start_btn.pack(side='left', padx=5)
        self.stop_btn = ttk.Button(btn_frame, text="Stop", command=self.stop_process, state='disabled')
        self.stop_btn.pack(side='left', padx=5)

        tab.columnconfigure(1, weight=1)

    def setup_decompress_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Decompression")

        # Patch File
        ttk.Label(tab, text="Patch (.hdiff):").grid(row=0, column=0, sticky='w', padx=5, pady=5)
        ttk.Entry(tab, textvariable=self.patch_file).grid(row=0, column=1, sticky='ew', padx=5, pady=5)
        ttk.Button(tab, text="Browse", command=self.browse_patch).grid(row=0, column=2, padx=5, pady=5)

        # Ref File
        ttk.Label(tab, text="Reference (Ref):").grid(row=1, column=0, sticky='w', padx=5, pady=5)
        ttk.Entry(tab, textvariable=self.ref_file).grid(row=1, column=1, sticky='ew', padx=5, pady=5)
        ttk.Button(tab, text="Browse", command=lambda: self.browse_file(self.ref_file, [("Reference files", "*.bak *.zip *.hdiff"), ("All files", "*.*")])).grid(row=1, column=2, padx=5, pady=5)

        # Output Dir
        ttk.Label(tab, text="Extraction Folder:").grid(row=2, column=0, sticky='w', padx=5, pady=5)
        ttk.Entry(tab, textvariable=self.dec_out_dir).grid(row=2, column=1, sticky='ew', padx=5, pady=5)
        ttk.Button(tab, text="Browse", command=lambda: self.browse_dir(self.dec_out_dir)).grid(row=2, column=2, padx=5, pady=5)

        # Progress
        self.dec_progress_bar = ttk.Progressbar(tab, variable=self.dec_progress_var, maximum=100)
        self.dec_progress_bar.grid(row=3, column=0, columnspan=3, sticky='ew', padx=5, pady=10)

        ttk.Label(tab, textvariable=self.dec_status_var).grid(row=4, column=0, columnspan=3, sticky='w', padx=5)

        # Buttons
        btn_frame = ttk.Frame(tab)
        btn_frame.grid(row=5, column=0, columnspan=3, pady=10)
        self.dec_start_btn = ttk.Button(btn_frame, text="Start Decompression", command=self.start_decompression)
        self.dec_start_btn.pack(side='left', padx=5)
        
        tab.columnconfigure(1, weight=1)

    def browse_dir(self, var):
        path = filedialog.askdirectory()
        if path:
            var.set(os.path.normpath(path))

    def browse_file(self, var, filetypes):
        path = filedialog.askopenfilename(filetypes=filetypes)
        if path:
            var.set(os.path.normpath(path))

    def browse_patch(self):
        path = filedialog.askopenfilename(filetypes=[("HDiff files", "*.hdiff"), ("All files", "*.*")])
        if path:
            path = os.path.normpath(path)
            self.patch_file.set(path)
            # Auto fill Ref if possible
            filename = os.path.basename(path)
            if filename.startswith("ref"):
                ref_part = filename.split('-')[0] # e.g. ref001
                dir_path = os.path.dirname(os.path.abspath(path))
                ref_dir = os.path.join(dir_path, ".ref")
                
                # Check for ref001.bak, ref001.zip, or any hdiff that produces ref001
                # like ref000-ref001.hdiff
                possible_patterns = [
                    os.path.join(ref_dir, f"{ref_part}.bak"),
                    os.path.join(ref_dir, f"{ref_part}.zip"),
                    os.path.join(dir_path, f"{ref_part}.bak"),
                    os.path.join(dir_path, f"{ref_part}.zip"),
                ]
                
                found = False
                # First check direct bak/zip
                for p in possible_patterns:
                    if os.path.exists(p):
                        self.ref_file.set(p)
                        found = True
                        break
                
                if not found:
                    # Check for chained refs like refXXX-ref001.hdiff
                    search_dirs = [dir_path]
                    if os.path.exists(ref_dir): search_dirs.append(ref_dir)
                    
                    for sd in search_dirs:
                        for f in os.listdir(sd):
                            if f.endswith(f"-{ref_part}.hdiff") or (f.startswith(f"{ref_part}-") and f.endswith(".hdiff")):
                                if f.endswith(f"-{ref_part}.hdiff"):
                                    self.ref_file.set(os.path.join(sd, f))
                                    found = True
                                    break
                        if found: break

    def stop_process(self):
        self.stop_requested = True
        self.log("Stopping...")

    def start_compression(self, in_path=None, out_path=None, ext=None, max_size=None, zip_refs=None):
        if self.root:
            if not self.in_dir.get() or not self.out_dir.get():
                messagebox.showerror("Error", "Please select input and output folders.")
                return
            self.stop_requested = False
            self.start_btn.config(state='disabled')
            self.stop_btn.config(state='normal')
            self.process_thread = threading.Thread(target=self.compress_worker)
            self.process_thread.start()
        else:
            self.compress_worker(in_path, out_path, ext, max_size, zip_refs)

    def get_exe_path(self, exe_name):
        path = shutil.which(exe_name)
        if not path:
            for p in [exe_name, f"./{exe_name}"]:
                if os.path.exists(p):
                    path = os.path.abspath(p)
                    break
        return path

    def compress_worker(self, in_path=None, out_path=None, ext=None, max_size=None, zip_refs=None):
        try:
            # Check for hdiffz.exe
            hdiffz_path = self.get_exe_path("hdiffz.exe")
            if not hdiffz_path:
                raise Exception("Could not find hdiffz.exe. Please place it in the script folder or system PATH.")

            # Get values from arguments or GUI
            in_path = in_path or self.in_dir.get()
            out_path = out_path or self.out_dir.get()
            ext = ext or self.file_ext_var.get()
            if max_size is None:
                try: max_size = float(self.max_size_var.get())
                except: max_size = 5.0
            zip_refs_enabled = zip_refs if zip_refs is not None else self.compress_refs.get()

            ref_path = os.path.join(out_path, ".ref")
            os.makedirs(out_path, exist_ok=True)
            os.makedirs(ref_path, exist_ok=True)

            ext = ext.lower()
            if not ext.startswith('.'): ext = '.' + ext
            
            max_size_bytes = max_size * 1024 * 1024

            # Sort files by modification time
            files = sorted([f for f in os.listdir(in_path) if f.lower().endswith(ext)], 
                           key=lambda x: os.path.getmtime(os.path.join(in_path, x)))
            
            if not files:
                if self.root:
                    self.root.after(0, lambda: messagebox.showinfo("Notice", f"No files found with extension {ext}"))
                else:
                    print(f"Notice: No files found with extension {ext}")
                return

            total_files = len(files)
            ref_index = 1
            current_ref_file = os.path.join(in_path, files[0])
            
            # Resume logic: Check for existing files in out_path/.ref
            start_index = 0
            ref_name = f"ref{ref_index:03d}"
            ref_bak_out = os.path.join(ref_path, f"{ref_name}{ext}")
            zip_path = os.path.join(ref_path, f"{ref_name}.zip")

            if os.path.exists(zip_path) or os.path.exists(ref_bak_out):
                self.log("Scanning previously compressed files...")
                start_index = 1
                for i, filename in enumerate(files[1:], 1):
                    patch_name = f"ref{ref_index:03d}-{filename}.hdiff"
                    patch_path = os.path.join(out_path, patch_name)
                    
                    if os.path.exists(patch_path):
                        start_index = i + 1
                        # If the patch size was large, it triggered a new reference in the previous run
                        if os.path.getsize(patch_path) >= max_size_bytes:
                            ref_index += 1
                            current_ref_file = os.path.join(in_path, filename)
                    else:
                        break
            
            if start_index == 0:
                # Initial Reference (First run)
                self.log(f"Copying initial reference: {files[0]}")
                shutil.copy2(current_ref_file, ref_bak_out)
                
                # Create original-name patch for user identification
                identity_patch = os.path.join(out_path, f"{ref_name}-{files[0]}.hdiff")
                subprocess.run([hdiffz_path, "-c-lzma2", "-m-1", "-d", current_ref_file, current_ref_file, identity_patch], 
                               check=True, creationflags=0x08000000 if os.name == 'nt' else 0)

                if zip_refs_enabled:
                    self.log(f"Zipping reference {ref_name}")
                    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                        zf.write(ref_bak_out, os.path.basename(ref_bak_out))
                    os.remove(ref_bak_out)
                start_index = 1
            
            for i, filename in enumerate(files[start_index:], start_index):
                if self.stop_requested: break
                
                self.set_progress((i / total_files) * 100)
                current_file = os.path.join(in_path, filename)
                patch_name = f"ref{ref_index:03d}-{filename}.hdiff"
                patch_path = os.path.join(out_path, patch_name)
                
                self.log(f"Compressing: {filename}")
                
                # hdiffz -c-lzma2 -m-1 old new patch
                cmd = [hdiffz_path, "-c-lzma2", "-m-1", "-d", current_ref_file, current_file, patch_path]
                subprocess.run(cmd, check=True, creationflags=0x08000000 if os.name == 'nt' else 0)
                
                # Check size to determine if a new reference is needed
                if os.path.getsize(patch_path) >= max_size_bytes:
                    # New reference needed
                    old_ref_index = ref_index
                    ref_index += 1
                    new_ref_name = f"ref{ref_index:03d}"
                    self.log(f"New reference created: {new_ref_name}")
                    
                    # Create identity patch for the new reference
                    new_identity_patch = os.path.join(out_path, f"{new_ref_name}-{filename}.hdiff")
                    subprocess.run([hdiffz_path, "-c-lzma2", "-m-1", "-d", current_file, current_file, new_identity_patch], 
                                   check=True, creationflags=0x08000000 if os.name == 'nt' else 0)

                    if zip_refs_enabled:
                        # Create chain patch between references
                        ref_patch_name = f"ref{old_ref_index:03d}-{new_ref_name}.hdiff"
                        ref_patch_path = os.path.join(ref_path, ref_patch_name)
                        cmd_ref = [hdiffz_path, "-c-lzma2", "-m-1", "-d", current_ref_file, current_file, ref_patch_path]
                        subprocess.run(cmd_ref, check=True, creationflags=0x08000000 if os.name == 'nt' else 0)
                    else:
                        new_ref_bak_out = os.path.join(ref_path, f"{new_ref_name}{ext}")
                        shutil.copy2(current_file, new_ref_bak_out)
                    
                    # Update current reference
                    current_ref_file = current_file
                
            self.log("Work Completed" if not self.stop_requested else "Stopped")
            self.set_progress(100)
            
        except Exception as e:
            self.log(str(e), is_error=True)
            self.log("Operation Failed")
        finally:
            if self.root:
                self.root.after(0, lambda: self.start_btn.config(state='normal'))
                self.root.after(0, lambda: self.stop_btn.config(state='disabled'))

    def start_decompression(self, patch_path=None, ref_path=None, out_dir=None):
        if self.root:
            if not self.patch_file.get() or not self.dec_out_dir.get():
                messagebox.showerror("Error", "Please select files and extraction folder.")
                return
            self.dec_start_btn.config(state='disabled')
            threading.Thread(target=self.decompress_worker).start()
        else:
            self.decompress_worker(patch_path, ref_path, out_dir)

    def decompress_worker(self, patch_path=None, ref_path=None, out_dir=None):
        temp_files = []
        import tempfile
        temp_dir = tempfile.gettempdir()
        try:
            # Check for hpatchz.exe
            hpatchz_path = self.get_exe_path("hpatchz.exe")
            if not hpatchz_path:
                raise Exception("Could not find hpatchz.exe. Please place it in the script folder or system PATH.")

            patch_path = patch_path or self.patch_file.get()
            ref_path = ref_path or self.ref_file.get()
            out_dir = out_dir or self.dec_out_dir.get()
            os.makedirs(out_dir, exist_ok=True)
            
            self.log("Preparing reference file...", is_dec=True)
            
            actual_ref_bak = self.ensure_bak_ref(ref_path, temp_files, temp_dir, hpatchz_path)
            
            if not actual_ref_bak:
                raise Exception("Could not find or decompress reference.")

            patch_filename = os.path.basename(patch_path)
            # if it's refXXX-filename.bak.hdiff
            if '-' in patch_filename:
                target_filename = patch_filename.split('-', 1)[1].replace('.hdiff', '')
            else:
                target_filename = patch_filename + ".dec"
                
            out_file = os.path.join(out_dir, target_filename)

            self.log(f"Decompressing: {target_filename}", is_dec=True)
            cmd = [hpatchz_path, actual_ref_bak, patch_path, out_file]
            subprocess.run(cmd, check=True, creationflags=0x08000000 if os.name == 'nt' else 0)

            self.log("Decompression Completed", is_dec=True)
            self.set_progress(100, is_dec=True)
            
        except Exception as e:
            self.log(str(e), is_error=True, is_dec=True)
            self.log("Operation Failed", is_dec=True)
        finally:
            for f in temp_files:
                if os.path.exists(f):
                    try: os.remove(f)
                    except: pass
            if self.root:
                self.root.after(0, lambda: self.dec_start_btn.config(state='normal'))

    def ensure_bak_ref(self, ref_path, temp_list, temp_dir, hpatchz_path):
        if not ref_path or not os.path.exists(ref_path):
            return None
        
        if ref_path.lower().endswith('.bak'):
            return ref_path
        
        if ref_path.lower().endswith('.zip'):
            self.log(f"Extracting {os.path.basename(ref_path)}...", is_dec=True)
            with zipfile.ZipFile(ref_path, 'r') as zf:
                name = zf.namelist()[0]
                zf.extract(name, temp_dir)
                extracted = os.path.join(temp_dir, name)
                temp_list.append(extracted)
                return extracted

        if ref_path.lower().endswith('.hdiff'):
            self.log(f"Unchaining references: {os.path.basename(ref_path)}", is_dec=True)
            filename = os.path.basename(ref_path)
            parent_ref_name = filename.split('-')[0]
            dir_path = os.path.dirname(ref_path)
            ref_dir = os.path.join(dir_path, ".ref")
            
            parent_ref_path = None
            for ext in ['.bak', '.zip', '.hdiff']:
                # Check both current dir and .ref dir
                for sd in [dir_path, ref_dir]:
                    if not os.path.exists(sd): continue
                    p = os.path.join(sd, f"{parent_ref_name}{ext}")
                    if not os.path.exists(p) and ext == '.hdiff':
                        matches = [f for f in os.listdir(sd) if f.endswith(f"-{parent_ref_name}.hdiff")]
                        if matches: p = os.path.join(sd, matches[0])
                    
                    if os.path.exists(p):
                        parent_ref_path = p
                        break
                if parent_ref_path: break
            
            if not parent_ref_path:
                raise Exception(f"Could not find parent reference for {parent_ref_name}")
            
            parent_bak = self.ensure_bak_ref(parent_ref_path, temp_list, temp_dir, hpatchz_path)
            
            this_ref_name = filename.split('-')[1].replace('.hdiff', '')
            if not this_ref_name.endswith('.bak'): this_ref_name += '.bak'
            
            this_ref_bak = os.path.join(temp_dir, this_ref_name)
            cmd = [hpatchz_path, parent_bak, ref_path, this_ref_bak]
            subprocess.run(cmd, check=True, creationflags=0x08000000 if os.name == 'nt' else 0)
            temp_list.append(this_ref_bak)
            return this_ref_bak
        return None

def main():
    if len(sys.argv) > 1:
        parser = argparse.ArgumentParser(description="BAK Differential Compressor CLI")
        subparsers = parser.add_subparsers(dest="command", help="Commands")

        # Compress
        c_parser = subparsers.add_parser("compress", help="Compress files")
        c_parser.add_argument("-i", "--input", required=True, help="Input directory")
        c_parser.add_argument("-o", "--output", required=True, help="Output directory")
        c_parser.add_argument("-e", "--ext", default=".bak", help="File extension (default: .bak)")
        c_parser.add_argument("-s", "--size", type=float, default=5.0, help="Max patch size in MB (default: 5.0)")
        c_parser.add_argument("--no-zip", action="store_false", dest="zip_refs", help="Disable zipping references")

        # Decompress
        d_parser = subparsers.add_parser("decompress", help="Decompress a file")
        d_parser.add_argument("-p", "--patch", required=True, help="Patch file (.hdiff)")
        d_parser.add_argument("-r", "--ref", required=True, help="Reference file (.bak, .zip, .hdiff)")
        d_parser.add_argument("-o", "--output", required=True, help="Output directory")

        args = parser.parse_args()
        app = BakCompressorApp(root=None)

        if args.command == "compress":
            app.start_compression(args.input, args.output, args.ext, args.size, args.zip_refs)
        elif args.command == "decompress":
            app.start_decompression(args.patch, args.ref, args.output)
    else:
        root = tk.Tk()
        app = BakCompressorApp(root)
        root.mainloop()

if __name__ == "__main__":
    main()
