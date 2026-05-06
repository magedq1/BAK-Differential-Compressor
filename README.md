# BAK Differential Compressor (hdiffz) 🚀

A smart and efficient tool designed to drastically reduce backup storage requirements using differential compression. By leveraging the `hdiffz` engine, this tool stores only the "differences" between backup versions, saving massive amounts of disk space.

## ✨ Key Features

*   **Massive Space Savings:** Instead of storing a full file for every backup, it stores small patches containing only the changes relative to a reference file.
*   **Smart Incremental Processing (Resume):** Automatically detects previously processed files and skips them, allowing you to resume work instantly on new files.
*   **Flexible Retention:** The reference structure allows you to delete old `.hdiff` versions you no longer need without breaking the ability to restore other versions.
*   **High Performance:** Fast compression and decompression powered by the `lzma2` algorithm.
*   **Dual Interface:** Includes both a user-friendly Graphical User Interface (GUI) and a powerful Command Line Interface (CLI) for automation.
*   **Safe Organization:** Core reference files are stored in a hidden `.ref` subdirectory to prevent accidental deletion.

---

## 🖥️ Graphical User Interface (GUI)

To launch the GUI, simply run the script without any arguments:
```bash
python bak_compressor.py
```
The GUI allows you to easily browse folders, monitor progress bars, and adjust compression settings with a few clicks.

---

## 💻 Command Line Interface (CLI)

The CLI is ideal for server environments and automated backup scripts.

### 1. Compression
Compress all files (e.g., `.bak`) within a directory.

**Base Command:**
```bash
python bak_compressor.py compress -i "/path/to/input" -o "/path/to/output"
```

**Available Options:**
*   `-e` or `--ext`: Specify the file extension (default: `.bak`).
*   `-s` or `--size`: Maximum patch size in MB before a new reference is created (default: `5.0`).
*   `--no-zip`: Disable zipping of core references (keeps them as raw files).

**Example:**
```bash
python bak_compressor.py compress -i "./backups" -o "./compressed_storage" -s 10.0
```

### 2. Decompression
Restore an original file from a differential patch (`.hdiff`).

**Base Command:**
```bash
python bak_compressor.py decompress -p "/path/to/patch.hdiff" -r "/path/to/reference" -o "/path/to/extract"
```

**Example:**
```bash
python bak_compressor.py decompress -p "./out/ref001-data.bak.hdiff" -r "./out/.ref/ref001.zip" -o "./restored"
```

---

## 🛠️ How it Works (Technical Deep Dive)

This tool is designed for developers who need to understand the underlying logic before forking or contributing. It follows a **Reference-Based Differential Chain** strategy.

### 1. File Sorting & Initialization
The program scans the input directory and sorts files by their **modification time (mtime)**. The oldest file in the set is chosen as the first base reference (`ref001`).

### 2. Differential Patching
Each subsequent file is compared against the current base reference using `hdiffz.exe` (with `lzma2` compression). A patch file is generated: `refXXX-[original_filename].hdiff`.

### 3. Reference Rotation (The Threshold Logic)
To prevent patches from becoming too large (which would happen if the current file diverges significantly from the reference), the tool monitors the size of the generated `.hdiff` file:
*   If the patch size stays **below** the user-defined limit (`-s` or `5MB` default), the tool continues using the same reference.
*   If the patch size **exceeds** the limit, the tool "rotates" the reference. The current file becomes the **new base reference** (e.g., `ref002`).

### 4. Reference Chaining
When a rotation occurs, the tool ensures the chain is not broken. It creates a **Chain Patch** between the old reference and the new one (e.g., `ref001-ref002.hdiff`). 
*   This allows the system to reconstruct any file in the history starting from only the very first `ref001`.
*   All core references and chain patches are stored in the hidden `.ref` folder.

### 5. Smart Resume Logic
The tool is stateless. On every run, it performs a **Pre-flight Check**:
1.  It scans the output directory and `.ref` folder.
2.  It matches the input files against existing patches.
3.  It reconstructs the `ref_index` and the current `current_ref_file` based on the last successful patch found.
4.  It skips all processed files and resumes work from the first missing patch.

### 6. Identification Patches
Since base references are renamed to `refXXX` for consistency, the tool creates an "Identity Patch" (a self-patch) with the original filename (e.g., `ref001-[original_name].bak.hdiff`). This allows users to see exactly which file served as the base for that reference block without checking logs.

---

## 📂 Output Structure Detail

```text
output_dir/
├── .ref/                   <-- Critical: Core data (Hidden)
│   ├── ref001.zip          <-- Initial base file (Compressed)
│   ├── ref001-ref002.hdiff <-- Link between references
│   └── ref002.zip          <-- Next reference (if rotation occurred)
├── ref001-FileA.bak.hdiff  <-- Small patch for FileA
├── ref001-FileB.bak.hdiff  <-- Small patch for FileB
└── ref002-FileC.bak.hdiff  <-- Patch for FileC (using new reference)
```

---

## ⚙️ Requirements

1.  **Python 3.x**
2.  `hdiffz.exe` and `hpatchz.exe` must be in the script's directory or available in your system **PATH**.

---

## 📂 Output Structure

*   **Main Directory:** Contains identifiable `.hdiff` patches named after your original files.
*   **`.ref` Folder:** A hidden subdirectory containing the base references and chained data (Do not delete this if you want to keep your backups restorable).

---

## 🤝 Contributing
Contributions are welcome! Feel free to open issues or submit pull requests on GitHub.
