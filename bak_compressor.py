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

        # Checkbox
        self.compress_refs = tk.BooleanVar(value=True)
        ttk.Checkbutton(tab, text="ضغط النسخ المرجعية (Reference Compression)", variable=self.compress_refs).grid(row=2, column=0, columnspan=2, sticky='w', padx=5, pady=5)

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
                dir_path = os.path.dirname(path)
                
                # Check for ref001.bak, ref001.zip, or ref000-ref001.hdiff
                possible_refs = [
                    f"{ref_part}.bak",
                    f"{ref_part}.zip",
                ]
                # Also check if it's a chained ref like ref001-ref002.hdiff
                for pr in possible_refs:
                    p = os.path.join(dir_path, pr)
                    if os.path.exists(p):
                        self.ref_file.set(p)
                        break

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

    def compress_worker(self):
        try:
            # Check for hdiffz.exe
            if not shutil.which("hdiffz.exe") and not os.path.exists("hdiffz.exe"):
                raise Exception("تعذر العثور على hdiffz.exe. يرجى وضعه في نفس المجلد أو في PATH.")

            in_path = self.in_dir.get()
            out_path = self.out_dir.get()
            os.makedirs(out_path, exist_ok=True)

            files = sorted([f for f in os.listdir(in_path) if f.lower().endswith('.bak')], 
                           key=lambda x: os.path.getmtime(os.path.join(in_path, x)))
            
            if not files:
                self.root.after(0, lambda: messagebox.showinfo("تنبيه", "لا توجد ملفات .bak"))
                return

            total_files = len(files)
            ref_index = 1
            current_ref_file = os.path.join(in_path, files[0])
            
            # Initial Reference
            ref_name = f"ref{ref_index:03d}"
            ref_bak_out = os.path.join(out_path, f"{ref_name}.bak")
            
            self.status_var.set(f"نسخ المرجع الأول: {files[0]}")
            shutil.copy2(current_ref_file, ref_bak_out)
            
            if self.compress_refs.get():
                self.status_var.set(f"ضغط المرجع {ref_name} إلى ZIP")
                zip_path = os.path.join(out_path, f"{ref_name}.zip")
                with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                    zf.write(ref_bak_out, os.path.basename(ref_bak_out))
                os.remove(ref_bak_out)
            
            # For chaining hdiff references
            last_ref_bak = current_ref_file 

            for i, filename in enumerate(files[1:], 1):
                if self.stop_requested: break
                
                self.progress_var.set((i / total_files) * 100)
                current_file = os.path.join(in_path, filename)
                patch_name = f"ref{ref_index:03d}-{filename}.hdiff"
                patch_path = os.path.join(out_path, patch_name)
                
                self.status_var.set(f"ضغط: {filename}")
                
                # hdiffz -c-lzma2 -m-1 old new patch
                cmd = ["hdiffz.exe", "-c-lzma2", "-m-1", "-d", current_ref_file, current_file, patch_path]
                subprocess.run(cmd, check=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
                
                # Check size
                if os.path.getsize(patch_path) >= 5 * 1024 * 1024:
                    # New reference needed
                    old_ref_index = ref_index
                    ref_index += 1
                    new_ref_name = f"ref{ref_index:03d}"
                    self.status_var.set(f"مرجع جديد: {new_ref_name}")
                    
                    new_ref_bak_out = os.path.join(out_path, f"{new_ref_name}.bak")
                    shutil.copy2(current_file, new_ref_bak_out)
                    
                    if self.compress_refs.get():
                        # Compress ref relative to previous ref
                        ref_patch_name = f"ref{old_ref_index:03d}-{new_ref_name}.hdiff"
                        ref_patch_path = os.path.join(out_path, ref_patch_name)
                        cmd_ref = ["hdiffz.exe", "-c-lzma2", "-m-1", "-d", current_ref_file, current_file, ref_patch_path]
                        subprocess.run(cmd_ref, check=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
                        os.remove(new_ref_bak_out)
                    
                    # Update current ref
                    current_ref_file = current_file
                    # We might want to keep the current patch or delete it? 
                    # Usually, if we just became a ref, we don't need the patch against the old ref for THIS file.
                    # But the requirement says "if we reached 5mb last file becomes reference".
                    # Let's keep the patch anyway as it's already generated, or delete it to save space?
                    # The user says "الملفات الناتجة ستكون على شكلين... المرجعية... والمولدة ب hdiffz"
                    # If it's a reference, it's already stored.
                
            self.status_var.set("اكتمل العمل" if not self.stop_requested else "تم الإيقاف")
            self.progress_var.set(100)
            
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("خطأ", str(e)))
            self.status_var.set("فشل العملية")
        finally:
            self.start_btn.config(state='normal')
            self.stop_btn.config(state='disabled')

    def start_decompression(self):
        if not self.patch_file.get() or not self.dec_out_dir.get():
            messagebox.showerror("خطأ", "يرجى تحديد الملفات والمجلدات")
            return
        
        self.dec_start_btn.config(state='disabled')
        threading.Thread(target=self.decompress_worker).start()

    def decompress_worker(self):
        temp_files = []
        try:
            # Check for hpatchz.exe
            if not shutil.which("hpatchz.exe") and not os.path.exists("hpatchz.exe"):
                raise Exception("تعذر العثور على hpatchz.exe. يرجى وضعه في نفس المجلد أو في PATH.")

            patch_path = self.patch_file.get()
            ref_path = self.ref_file.get()
            out_dir = self.dec_out_dir.get()
            os.makedirs(out_dir, exist_ok=True)
            
            self.dec_status_var.set("تجهيز الملف المرجعي...")
            
            actual_ref_bak = self.ensure_bak_ref(ref_path, temp_files)
            
            if not actual_ref_bak:
                raise Exception("تعذر العثور على المرجع أو فك ضغطه")

            patch_filename = os.path.basename(patch_path)
            # if it's refXXX-filename.bak.hdiff
            target_filename = patch_filename.split('-', 1)[1].replace('.hdiff', '')
            out_file = os.path.join(out_dir, target_filename)

            self.dec_status_var.set(f"فك ضغط: {target_filename}")
            cmd = ["hpatchz.exe", actual_ref_bak, patch_path, out_file]
            subprocess.run(cmd, check=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)

            self.dec_status_var.set("اكتمل فك الضغط")
            self.dec_progress_var.set(100)
            
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("خطأ", str(e)))
            self.dec_status_var.set("فشل العملية")
        finally:
            for f in temp_files:
                if os.path.exists(f):
                    try: os.remove(f)
                    except: pass
            self.dec_start_btn.config(state='normal')

    def ensure_bak_ref(self, ref_path, temp_list):
        if not ref_path or not os.path.exists(ref_path):
            return None
        
        if ref_path.lower().endswith('.bak'):
            return ref_path
        
        if ref_path.lower().endswith('.zip'):
            self.dec_status_var.set(f"استخراج {os.path.basename(ref_path)}...")
            with zipfile.ZipFile(ref_path, 'r') as zf:
                # Extract to same dir or temp
                name = zf.namelist()[0]
                zf.extract(name, os.path.dirname(ref_path))
                extracted = os.path.join(os.path.dirname(ref_path), name)
                temp_list.append(extracted)
                return extracted

        if ref_path.lower().endswith('.hdiff'):
            # Chained reference: ref001-ref002.hdiff
            self.dec_status_var.set(f"فك سلسلة المراجع: {os.path.basename(ref_path)}")
            filename = os.path.basename(ref_path)
            # ref001-ref002.hdiff -> needs ref001
            parent_ref_name = filename.split('-')[0]
            dir_path = os.path.dirname(ref_path)
            
            parent_ref_path = None
            for ext in ['.bak', '.zip', '.hdiff']:
                p = os.path.join(dir_path, f"{parent_ref_name}{ext}")
                # if it's .hdiff, it might be ref000-ref001.hdiff
                if not os.path.exists(p) and ext == '.hdiff':
                    # Search for any file starting with ref(X-1)-refX.hdiff
                    matches = [f for f in os.listdir(dir_path) if f.startswith(parent_ref_name) and f.endswith('.hdiff') and '-' in f]
                    if matches: p = os.path.join(dir_path, matches[0])
                
                if os.path.exists(p):
                    parent_ref_path = p
                    break
            
            if not parent_ref_path:
                raise Exception(f"تعذر العثور على المرجع الأب لـ {parent_ref_name}")
            
            parent_bak = self.ensure_bak_ref(parent_ref_path, temp_list)
            
            # Now patch parent_bak with current hdiff to get this ref's bak
            # ref001-ref002.hdiff -> ref002.bak
            this_ref_name = filename.split('-')[1].replace('.hdiff', '')
            if not this_ref_name.endswith('.bak'): this_ref_name += '.bak'
            
            this_ref_bak = os.path.join(dir_path, this_ref_name)
            cmd = ["hpatchz.exe", parent_bak, ref_path, this_ref_bak]
            subprocess.run(cmd, check=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
            temp_list.append(this_ref_bak)
            return this_ref_bak

        return None

if __name__ == "__main__":
    # Check if hdiffz.exe and hpatchz.exe exist in path or current dir
    # For now assume they are in PATH or same dir.
    root = tk.Tk()
    app = BakCompressorApp(root)
    root.mainloop()
