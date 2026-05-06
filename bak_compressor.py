import os
import sys
import subprocess
import threading
import zipfile
import shutil
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

class BakCompressorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("BAK Differential Compressor (hdiffz)")
        self.root.geometry("600x500")
        
        self.stop_requested = False
        self.process_thread = None

        self.notebook = ttk.Notebook(root)
        self.notebook.pack(expand=True, fill='both', padx=10, pady=10)

        self.setup_compress_tab()
        self.setup_decompress_tab()

    def setup_compress_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="الضغط (Compression)")

        # Input Folder
        ttk.Label(tab, text="مجلد المدخلات:").grid(row=0, column=0, sticky='w', padx=5, pady=5)
        self.in_dir = tk.StringVar()
        ttk.Entry(tab, textvariable=self.in_dir).grid(row=0, column=1, sticky='ew', padx=5, pady=5)
        ttk.Button(tab, text="تصفح", command=lambda: self.browse_dir(self.in_dir)).grid(row=0, column=2, padx=5, pady=5)

        # Output Folder
        ttk.Label(tab, text="مجلد المخرجات:").grid(row=1, column=0, sticky='w', padx=5, pady=5)
        self.out_dir = tk.StringVar()
        ttk.Entry(tab, textvariable=self.out_dir).grid(row=1, column=1, sticky='ew', padx=5, pady=5)
        ttk.Button(tab, text="تصفح", command=lambda: self.browse_dir(self.out_dir)).grid(row=1, column=2, padx=5, pady=5)

        # Checkbox and Custom Settings
        settings_frame = ttk.Frame(tab)
        settings_frame.grid(row=2, column=0, columnspan=3, sticky='w', padx=5, pady=5)
        
        self.compress_refs = tk.BooleanVar(value=True)
        ttk.Checkbutton(settings_frame, text="ضغط النسخ المرجعية", variable=self.compress_refs).pack(side='left', padx=5)

        ttk.Label(settings_frame, text="امتداد الملفات:").pack(side='left', padx=5)
        self.file_ext_var = tk.StringVar(value=".bak")
        ttk.Entry(settings_frame, textvariable=self.file_ext_var, width=10).pack(side='left', padx=5)

        ttk.Label(settings_frame, text="الحجم الأقصى (MB):").pack(side='left', padx=5)
        self.max_size_var = tk.StringVar(value="5")
        ttk.Entry(settings_frame, textvariable=self.max_size_var, width=10).pack(side='left', padx=5)

        # Progress
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(tab, variable=self.progress_var, maximum=100)
        self.progress_bar.grid(row=3, column=0, columnspan=3, sticky='ew', padx=5, pady=10)

        self.status_var = tk.StringVar(value="جاهز")
        ttk.Label(tab, textvariable=self.status_var).grid(row=4, column=0, columnspan=3, sticky='w', padx=5)

        # Buttons
        btn_frame = ttk.Frame(tab)
        btn_frame.grid(row=5, column=0, columnspan=3, pady=10)
        self.start_btn = ttk.Button(btn_frame, text="بدء", command=self.start_compression)
        self.start_btn.pack(side='left', padx=5)
        self.stop_btn = ttk.Button(btn_frame, text="إيقاف", command=self.stop_process, state='disabled')
        self.stop_btn.pack(side='left', padx=5)

        tab.columnconfigure(1, weight=1)

    def setup_decompress_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="فك الضغط (Decompression)")

        # Patch File
        ttk.Label(tab, text="ملف hdiff:").grid(row=0, column=0, sticky='w', padx=5, pady=5)
        self.patch_file = tk.StringVar()
        ttk.Entry(tab, textvariable=self.patch_file).grid(row=0, column=1, sticky='ew', padx=5, pady=5)
        ttk.Button(tab, text="تصفح", command=self.browse_patch).grid(row=0, column=2, padx=5, pady=5)

        # Ref File
        ttk.Label(tab, text="ملف المرجع (Ref):").grid(row=1, column=0, sticky='w', padx=5, pady=5)
        self.ref_file = tk.StringVar()
        ttk.Entry(tab, textvariable=self.ref_file).grid(row=1, column=1, sticky='ew', padx=5, pady=5)
        ttk.Button(tab, text="تصفح", command=lambda: self.browse_file(self.ref_file, [("Reference files", "*.bak *.zip *.hdiff"), ("All files", "*.*")])).grid(row=1, column=2, padx=5, pady=5)

        # Output Dir
        ttk.Label(tab, text="مجلد الاستخراج:").grid(row=2, column=0, sticky='w', padx=5, pady=5)
        self.dec_out_dir = tk.StringVar()
        ttk.Entry(tab, textvariable=self.dec_out_dir).grid(row=2, column=1, sticky='ew', padx=5, pady=5)
        ttk.Button(tab, text="تصفح", command=lambda: self.browse_dir(self.dec_out_dir)).grid(row=2, column=2, padx=5, pady=5)

        # Progress
        self.dec_progress_var = tk.DoubleVar()
        self.dec_progress_bar = ttk.Progressbar(tab, variable=self.dec_progress_var, maximum=100)
        self.dec_progress_bar.grid(row=3, column=0, columnspan=3, sticky='ew', padx=5, pady=10)

        self.dec_status_var = tk.StringVar(value="جاهز")
        ttk.Label(tab, textvariable=self.dec_status_var).grid(row=4, column=0, columnspan=3, sticky='w', padx=5)

        # Buttons
        btn_frame = ttk.Frame(tab)
        btn_frame.grid(row=5, column=0, columnspan=3, pady=10)
        self.dec_start_btn = ttk.Button(btn_frame, text="بدء الفك", command=self.start_decompression)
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
        self.status_var.set("جاري الإيقاف...")

    def start_compression(self):
        if not self.in_dir.get() or not self.out_dir.get():
            messagebox.showerror("خطأ", "يرجى تحديد المجلدات")
            return
        
        self.stop_requested = False
        self.start_btn.config(state='disabled')
        self.stop_btn.config(state='normal')
        self.process_thread = threading.Thread(target=self.compress_worker)
        self.process_thread.start()

    def get_exe_path(self, exe_name):
        path = shutil.which(exe_name)
        if not path:
            for p in [exe_name, f"./{exe_name}"]:
                if os.path.exists(p):
                    path = os.path.abspath(p)
                    break
        return path

    def compress_worker(self):
        try:
            # Check for hdiffz.exe
            hdiffz_path = self.get_exe_path("hdiffz.exe")
            if not hdiffz_path:
                raise Exception("تعذر العثور على hdiffz.exe. يرجى وضعه في نفس المجلد أو في PATH.")

            in_path = self.in_dir.get()
            out_path = self.out_dir.get()
            ref_path = os.path.join(out_path, ".ref")
            os.makedirs(out_path, exist_ok=True)
            os.makedirs(ref_path, exist_ok=True)

            ext = self.file_ext_var.get().lower()
            if not ext.startswith('.'): ext = '.' + ext
            
            try:
                max_size_mb = float(self.max_size_var.get())
            except:
                max_size_mb = 5.0
            max_size_bytes = max_size_mb * 1024 * 1024

            files = sorted([f for f in os.listdir(in_path) if f.lower().endswith(ext)], 
                           key=lambda x: os.path.getmtime(os.path.join(in_path, x)))
            
            if not files:
                self.root.after(0, lambda: messagebox.showinfo("تنبيه", f"لا توجد ملفات {ext}"))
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
                self.root.after(0, lambda: self.status_var.set("فحص الملفات المضغوطة سابقاً..."))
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
                self.root.after(0, lambda fn=files[0]: self.status_var.set(f"نسخ المرجع الأول: {fn}"))
                shutil.copy2(current_ref_file, ref_bak_out)
                
                # Create original-name patch for user identification
                # This is a self-patch to keep the original name visible
                identity_patch = os.path.join(out_path, f"{ref_name}-{files[0]}.hdiff")
                subprocess.run([hdiffz_path, "-c-lzma2", "-m-1", "-d", current_ref_file, current_ref_file, identity_patch], 
                               check=True, creationflags=0x08000000 if os.name == 'nt' else 0)

                if self.compress_refs.get():
                    self.root.after(0, lambda rn=ref_name: self.status_var.set(f"ضغط المرجع {rn} إلى ZIP"))
                    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                        zf.write(ref_bak_out, os.path.basename(ref_bak_out))
                    os.remove(ref_bak_out)
                start_index = 1
            
            for i, filename in enumerate(files[start_index:], start_index):
                if self.stop_requested: break
                
                self.root.after(0, lambda val=(i / total_files) * 100: self.progress_var.set(val))
                current_file = os.path.join(in_path, filename)
                patch_name = f"ref{ref_index:03d}-{filename}.hdiff"
                patch_path = os.path.join(out_path, patch_name)
                
                self.root.after(0, lambda fn=filename: self.status_var.set(f"ضغط: {fn}"))
                
                # hdiffz -c-lzma2 -m-1 old new patch
                cmd = [hdiffz_path, "-c-lzma2", "-m-1", "-d", current_ref_file, current_file, patch_path]
                subprocess.run(cmd, check=True, creationflags=0x08000000 if os.name == 'nt' else 0)
                
                # Check size
                if os.path.getsize(patch_path) >= max_size_bytes:
                    # New reference needed
                    old_ref_index = ref_index
                    ref_index += 1
                    new_ref_name = f"ref{ref_index:03d}"
                    self.root.after(0, lambda nrn=new_ref_name: self.status_var.set(f"مرجع جديد: {nrn}"))
                    
                    # Create identity patch for the new reference
                    new_identity_patch = os.path.join(out_path, f"{new_ref_name}-{filename}.hdiff")
                    subprocess.run([hdiffz_path, "-c-lzma2", "-m-1", "-d", current_file, current_file, new_identity_patch], 
                                   check=True, creationflags=0x08000000 if os.name == 'nt' else 0)

                    if self.compress_refs.get():
                        # Compress ref relative to previous ref
                        ref_patch_name = f"ref{old_ref_index:03d}-{new_ref_name}.hdiff"
                        ref_patch_path = os.path.join(ref_path, ref_patch_name)
                        cmd_ref = [hdiffz_path, "-c-lzma2", "-m-1", "-d", current_ref_file, current_file, ref_patch_path]
                        subprocess.run(cmd_ref, check=True, creationflags=0x08000000 if os.name == 'nt' else 0)
                    else:
                        new_ref_bak_out = os.path.join(ref_path, f"{new_ref_name}{ext}")
                        shutil.copy2(current_file, new_ref_bak_out)
                    
                    # Update current ref
                    current_ref_file = current_file
                
            self.root.after(0, lambda: self.status_var.set("اكتمل العمل" if not self.stop_requested else "تم الإيقاف"))
            self.root.after(0, lambda: self.progress_var.set(100))
            
        except Exception as e:
            self.root.after(0, lambda msg=str(e): messagebox.showerror("خطأ", msg))
            self.root.after(0, lambda: self.status_var.set("فشل العملية"))
        finally:
            self.root.after(0, lambda: self.start_btn.config(state='normal'))
            self.root.after(0, lambda: self.stop_btn.config(state='disabled'))

    def start_decompression(self):
        if not self.patch_file.get() or not self.dec_out_dir.get():
            messagebox.showerror("خطأ", "يرجى تحديد الملفات والمجلدات")
            return
        
        self.dec_start_btn.config(state='disabled')
        threading.Thread(target=self.decompress_worker).start()

    def decompress_worker(self):
        temp_files = []
        import tempfile
        temp_dir = tempfile.gettempdir()
        try:
            # Check for hpatchz.exe
            hpatchz_path = self.get_exe_path("hpatchz.exe")
            if not hpatchz_path:
                raise Exception("تعذر العثور على hpatchz.exe. يرجى وضعه في نفس المجلد أو في PATH.")

            patch_path = self.patch_file.get()
            ref_path = self.ref_file.get()
            out_dir = self.dec_out_dir.get()
            os.makedirs(out_dir, exist_ok=True)
            
            self.root.after(0, lambda: self.dec_status_var.set("تجهيز الملف المرجعي..."))
            
            actual_ref_bak = self.ensure_bak_ref(ref_path, temp_files, temp_dir, hpatchz_path)
            
            if not actual_ref_bak:
                raise Exception("تعذر العثور على المرجع أو فك ضغطه")

            patch_filename = os.path.basename(patch_path)
            # if it's refXXX-filename.bak.hdiff
            if '-' in patch_filename:
                target_filename = patch_filename.split('-', 1)[1].replace('.hdiff', '')
            else:
                target_filename = patch_filename + ".dec"
                
            out_file = os.path.join(out_dir, target_filename)

            self.root.after(0, lambda tf=target_filename: self.dec_status_var.set(f"فك ضغط: {tf}"))
            cmd = [hpatchz_path, actual_ref_bak, patch_path, out_file]
            # Use 0x08000000 for CREATE_NO_WINDOW on Windows
            subprocess.run(cmd, check=True, creationflags=0x08000000 if os.name == 'nt' else 0)

            self.root.after(0, lambda: self.dec_status_var.set("اكتمل فك الضغط"))
            self.root.after(0, lambda: self.dec_progress_var.set(100))
            
        except Exception as e:
            self.root.after(0, lambda msg=str(e): messagebox.showerror("خطأ", msg))
            self.root.after(0, lambda: self.dec_status_var.set("فشل العملية"))
        finally:
            for f in temp_files:
                if os.path.exists(f):
                    try: os.remove(f)
                    except: pass
            self.root.after(0, lambda: self.dec_start_btn.config(state='normal'))

    def ensure_bak_ref(self, ref_path, temp_list, temp_dir, hpatchz_path):
        if not ref_path or not os.path.exists(ref_path):
            return None
        
        if ref_path.lower().endswith('.bak'):
            return ref_path
        
        if ref_path.lower().endswith('.zip'):
            self.root.after(0, lambda bn=os.path.basename(ref_path): self.dec_status_var.set(f"استخراج {bn}..."))
            with zipfile.ZipFile(ref_path, 'r') as zf:
                name = zf.namelist()[0]
                # Extract to system temp dir
                zf.extract(name, temp_dir)
                extracted = os.path.join(temp_dir, name)
                temp_list.append(extracted)
                return extracted

        if ref_path.lower().endswith('.hdiff'):
            # Chained reference: ref001-ref002.hdiff
            self.root.after(0, lambda bn=os.path.basename(ref_path): self.dec_status_var.set(f"فك سلسلة المراجع: {bn}"))
            filename = os.path.basename(ref_path)
            # ref001-ref002.hdiff -> needs ref001
            parent_ref_name = filename.split('-')[0]
            dir_path = os.path.dirname(ref_path)
            
            parent_ref_path = None
            for ext in ['.bak', '.zip', '.hdiff']:
                p = os.path.join(dir_path, f"{parent_ref_name}{ext}")
                # if it's .hdiff, it might be ref000-ref001.hdiff
                if not os.path.exists(p) and ext == '.hdiff':
                    # Search for any file ending with -ref001.hdiff
                    matches = [f for f in os.listdir(dir_path) if f.endswith(f"-{parent_ref_name}.hdiff")]
                    if matches: p = os.path.join(dir_path, matches[0])
                
                if os.path.exists(p):
                    parent_ref_path = p
                    break
            
            if not parent_ref_path:
                raise Exception(f"تعذر العثور على المرجع الأب لـ {parent_ref_name}")
            
            parent_bak = self.ensure_bak_ref(parent_ref_path, temp_list, temp_dir, hpatchz_path)
            
            # Now patch parent_bak with current hdiff to get this ref's bak
            this_ref_name = filename.split('-')[1].replace('.hdiff', '')
            if not this_ref_name.endswith('.bak'): this_ref_name += '.bak'
            
            this_ref_bak = os.path.join(temp_dir, this_ref_name)
            cmd = [hpatchz_path, parent_bak, ref_path, this_ref_bak]
            subprocess.run(cmd, check=True, creationflags=0x08000000 if os.name == 'nt' else 0)
            temp_list.append(this_ref_bak)
            return this_ref_bak

        return None

if __name__ == "__main__":
    # Check if hdiffz.exe and hpatchz.exe exist in path or current dir
    # For now assume they are in PATH or same dir.
    root = tk.Tk()
    app = BakCompressorApp(root)
    root.mainloop()
