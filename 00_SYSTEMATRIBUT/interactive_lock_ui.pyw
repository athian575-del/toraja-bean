import os
import subprocess
import webview
from collections import defaultdict

# Dapatkan path tempat script ini berada
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
# Base dir (Root Project) diasumsikan berada 1 tingkat di atas folder script ini
BASE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, '..'))
# Baca frozen_list.txt langsung dari folder yang sama dengan script
FROZEN_LIST_PATH = os.path.join(SCRIPT_DIR, "frozen_list.txt")

class LockApi:
    def __init__(self, window):
        self.window = window

    def get_data(self):
        if not os.path.exists(FROZEN_LIST_PATH):
            return {"error": "frozen_list.txt tidak ditemukan."}
        
        with open(FROZEN_LIST_PATH, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        groups = defaultdict(list)
        
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            clean_path = line.replace('/', '\\')
            full_path = os.path.join(BASE_DIR, clean_path)
            
            parts = clean_path.split('\\')
            group_name = parts[0] if len(parts) > 1 else "Root"
            
            is_locked = False
            exists = os.path.exists(full_path)
            if exists:
                is_locked = not os.access(full_path, os.W_OK)
                
            groups[group_name].append({
                "path": clean_path,
                "filename": parts[-1],
                "locked": is_locked,
                "exists": exists
            })
            
        for g in groups:
            groups[g].sort(key=lambda x: x['filename'].lower())
            
        sorted_groups = [{"group": k, "files": groups[k]} for k in sorted(groups.keys())]
        
        return {"data": sorted_groups}

    def apply_batch(self, lock_paths, unlock_paths):
        success_count = 0
        errors = []
        
        for path in lock_paths:
            full_path = os.path.join(BASE_DIR, path)
            if os.path.exists(full_path):
                try:
                    subprocess.run(['attrib', '+r', full_path], check=True, creationflags=subprocess.CREATE_NO_WINDOW)
                    success_count += 1
                except Exception as e:
                    errors.append(f"Gagal kunci {path}: {str(e)}")
                    
        for path in unlock_paths:
            full_path = os.path.join(BASE_DIR, path)
            if os.path.exists(full_path):
                try:
                    subprocess.run(['attrib', '-r', full_path], check=True, creationflags=subprocess.CREATE_NO_WINDOW)
                    success_count += 1
                except Exception as e:
                    errors.append(f"Gagal buka {path}: {str(e)}")
                    
        if errors:
            return {"success": False, "message": "\\n".join(errors)}
            
        return {"success": True, "message": f"Berhasil memodifikasi atribut {success_count} file."}


HTML_CONTENT = """
<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CC-Guard Enterprise — OS-Level Read-Only Manager</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-app: #F1F5F9;
            --bg-surface: #FFFFFF;
            --bg-header-strip: #F8FAFC;
            --bg-toolbar: #FFFFFF;
            
            --text-primary: #0F172A;
            --text-secondary: #334155;
            --text-muted: #64748B;
            
            --accent: #2563EB;
            --accent-hover: #1D4ED8;
            
            --border-firm: #CBD5E1;
            --border-subtle: #E2E8F0;
            
            --shadow-firm: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
            
            --radius-sm: 4px;
            --radius-md: 6px;
            --radius-lg: 8px;
        }

        * { margin: 0; padding: 0; box-sizing: border-box; font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }
        
        body {
            background-color: var(--bg-app);
            color: var(--text-primary);
            display: flex;
            flex-direction: column;
            height: 100vh;
            overflow: hidden;
            font-size: 13px;
            -webkit-font-smoothing: antialiased;
        }

        /* Webkit Scrollbar */
        ::-webkit-scrollbar { width: 5px; height: 5px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: #CBD5E1; border-radius: 3px; }
        ::-webkit-scrollbar-thumb:hover { background: #94A3B8; }

        /* Integrated Application Toolbar */
        .system-toolbar {
            background: var(--bg-toolbar);
            border-bottom: 1px solid var(--border-firm);
            padding: 0 24px;
            height: 50px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-shrink: 0;
            z-index: 20;
            box-shadow: var(--shadow-firm);
        }
        
        .toolbar-left {
            display: flex;
            align-items: center;
            gap: 12px;
        }
        .app-icon {
            width: 26px;
            height: 26px;
            background: #EFF6FF;
            border: 1px solid #BFDBFE;
            border-radius: var(--radius-md);
            display: flex;
            align-items: center;
            justify-content: center;
            color: var(--accent);
        }
        .app-icon svg { width: 15px; height: 15px; }
        
        .toolbar-title-wrap {
            display: flex;
            align-items: baseline;
            gap: 10px;
        }
        .toolbar-title {
            font-size: 14px;
            font-weight: 700;
            color: var(--text-primary);
            letter-spacing: -0.01em;
        }
        .toolbar-tag {
            font-size: 11px;
            font-weight: 600;
            color: var(--text-muted);
            background: #F1F5F9;
            border: 1px solid #E2E8F0;
            padding: 2px 8px;
            border-radius: var(--radius-sm);
        }
        
        .toolbar-right {
            display: flex;
            align-items: center;
            gap: 14px;
        }

        /* Search Input */
        .search-wrapper {
            position: relative;
            display: flex;
            align-items: center;
        }
        .search-wrapper svg {
            position: absolute;
            left: 10px;
            width: 14px;
            height: 14px;
            color: var(--text-muted);
        }
        .search-box {
            background: #F8FAFC;
            border: 1px solid var(--border-firm);
            border-radius: var(--radius-md);
            padding: 0 12px 0 30px;
            height: 30px;
            color: var(--text-primary);
            font-size: 12px;
            font-weight: 500;
            width: 260px;
            outline: none;
            transition: all 0.15s;
        }
        .search-box:focus { 
            background: #FFFFFF; 
            border-color: var(--accent); 
            box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.1); 
        }

        /* Global Toggle */
        .global-toggle {
            display: flex;
            align-items: center;
            gap: 8px;
            background: #F8FAFC;
            border: 1px solid var(--border-firm);
            padding: 0 14px;
            height: 30px;
            border-radius: var(--radius-md);
            cursor: pointer;
            transition: all 0.15s;
            user-select: none;
            font-size: 12px;
            font-weight: 600;
            color: var(--text-primary);
        }
        .global-toggle:hover { 
            background: #F1F5F9; 
            border-color: #94A3B8;
        }

        /* Symmetrical 3-Column Studio Grid */
        main.grid-area {
            flex: 1;
            padding: 12px 18px;
            display: grid;
            grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) minmax(0, 1fr);
            gap: 14px;
            align-items: stretch; /* Columns stretch symmetrically */
            height: calc(100vh - 50px);
            overflow-y: auto; /* Active scroll if window is ever smaller than content */
            overflow-x: hidden;
            padding-bottom: 24px;
        }

        .col-stream {
            display: flex;
            flex-direction: column;
            gap: 12px;
            min-width: 0;
            width: 100%;
            height: 100%;
        }

        /* Category Window/Box - Firm, Crisp & Symmetrical */
        .group-box { 
            background: var(--bg-surface);
            border: 1px solid var(--border-firm);
            border-radius: var(--radius-md);
            box-shadow: var(--shadow-firm);
            overflow: hidden;
            display: flex;
            flex-direction: column;
            width: 100%;
            min-width: 0;
            max-height: 100%;
        }

        /* Last box in each column stretches to touch the exact same bottom line! */
        .group-box.stretch-box {
            flex: 1;
            min-height: 0;
        }
        
        .group-header {
            background: var(--bg-header-strip);
            border-bottom: 1px solid var(--border-subtle);
            padding: 7px 12px;
            display: flex;
            align-items: center;
            gap: 10px;
            min-width: 0;
            flex-shrink: 0;
        }
        
        .group-icon {
            width: 20px;
            height: 20px;
            border-radius: 4px;
            background: #E2E8F0;
            color: #334155;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }
        .group-icon svg { width: 12px; height: 12px; }

        .group-title {
            font-weight: 700;
            font-size: 11.5px;
            color: var(--text-primary);
            text-transform: uppercase;
            letter-spacing: 0.04em;
            flex: 1;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .group-badge {
            font-size: 10.5px;
            font-weight: 600;
            color: var(--text-muted);
            background: #FFFFFF;
            border: 1px solid var(--border-subtle);
            padding: 1px 6px;
            border-radius: 3px;
        }

        /* File List - Inline compact layout so total height is ~450px (fits easily on any screen without clipping) */
        .file-list {
            display: flex;
            flex-direction: column;
            overflow-y: auto; /* Active scrollbar if content height ever exceeds box height */
            overflow-x: hidden;
            flex: 1;
            min-height: 0;
        }

        .file-row {
            display: flex;
            align-items: center;
            padding: 5px 12px;
            border-bottom: 1px solid #F8FAFC;
            transition: background 0.1s;
            min-width: 0;
            min-height: 27px;
        }
        .file-row:last-child {
            border-bottom: none;
        }
        .file-row:hover { background: #F8FAFC; }
        .file-row.is-missing { opacity: 0.5; }

        .file-label {
            display: flex;
            align-items: center;
            cursor: pointer;
            gap: 10px;
            user-select: none;
            width: 100%;
            min-width: 0;
        }

        /* INLINE compact arrangement: filename and relative path on the same line! */
        .file-info {
            display: flex;
            align-items: baseline;
            gap: 8px;
            overflow: hidden;
            flex: 1;
            min-width: 0;
        }
        
        .file-name {
            font-weight: 600;
            font-size: 12.5px;
            color: var(--text-primary);
            white-space: nowrap;
            flex-shrink: 0;
        }

        .file-path {
            font-family: 'JetBrains Mono', 'Consolas', monospace;
            font-size: 11px;
            color: var(--text-muted);
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        /* Checkbox - Sharp Square */
        input[type="checkbox"] {
            appearance: none;
            width: 14px;
            height: 14px;
            border: 1px solid #94A3B8;
            border-radius: 3px;
            cursor: pointer;
            position: relative;
            transition: all 0.1s;
            flex-shrink: 0;
            background: #FFFFFF;
        }
        input[type="checkbox"]:hover {
            border-color: var(--accent);
        }
        input[type="checkbox"]:checked {
            background-color: var(--accent);
            border-color: var(--accent);
        }
        input[type="checkbox"]:checked::after {
            content: '';
            position: absolute;
            left: 3.5px;
            top: 1px;
            width: 3.5px;
            height: 6.5px;
            border: solid white;
            border-width: 0 1.5px 1.5px 0;
            transform: rotate(45deg);
        }
        input[type="checkbox"].is-changed {
            border-color: #D97706;
            background-color: #FFFBEB;
        }
        input[type="checkbox"].is-changed:checked {
            background-color: #D97706;
            border-color: #D97706;
        }

        /* Status Badge */
        .status-badge {
            font-size: 9.5px;
            font-weight: 700;
            padding: 1.5px 6px;
            border-radius: var(--radius-sm);
            letter-spacing: 0.04em;
            flex-shrink: 0;
            border: 1px solid transparent;
        }
        .status-badge.missing { 
            background: #FEF2F2; 
            border-color: #FECACA; 
            color: #DC2626; 
        }
        .status-badge.locked { 
            background: #F8FAFC; 
            border-color: #E2E8F0; 
            color: #64748B; 
        }
        .status-badge.unlocked { 
            background: #FFFBEB; 
            border-color: #FDE68A; 
            color: #B45309; 
        }

        /* OS Action Dock (Floating Bottom Bar) */
        .action-dock-container {
            position: absolute;
            bottom: 16px;
            left: 0;
            right: 0;
            display: flex;
            justify-content: center;
            pointer-events: none;
            z-index: 100;
            transform: translateY(100px);
            transition: transform 0.25s cubic-bezier(0.16, 1, 0.3, 1);
        }
        .action-dock-container.show {
            transform: translateY(0);
        }
        
        .action-dock {
            background: #0F172A;
            border: 1px solid #334155;
            color: #FFFFFF;
            padding: 8px 10px 8px 18px;
            border-radius: 8px;
            box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.3), 0 8px 10px -6px rgba(0, 0, 0, 0.3);
            display: flex;
            align-items: center;
            gap: 20px;
            pointer-events: auto;
        }
        
        .dock-stats {
            display: flex;
            align-items: center;
            gap: 12px;
        }
        .dock-badge {
            background: #2563EB;
            color: white;
            font-size: 11px;
            font-weight: 700;
            padding: 3px 8px;
            border-radius: 4px;
        }
        .dock-summary {
            font-size: 12.5px;
            font-weight: 500;
            color: #E2E8F0;
        }
        
        .dock-actions {
            display: flex;
            gap: 6px;
        }
        
        .btn {
            border: 1px solid transparent;
            padding: 6px 14px;
            border-radius: 5px;
            font-size: 12px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.15s;
        }
        .btn-ghost { 
            background: transparent; 
            color: #94A3B8; 
            border-color: #334155;
        }
        .btn-ghost:hover { 
            background: #1E293B; 
            color: #FFFFFF; 
            border-color: #475569;
        }
        
        .btn-primary { 
            background: #2563EB; 
            color: #FFFFFF;
            border-color: #3B82F6;
        }
        .btn-primary:hover { 
            background: #1D4ED8; 
        }
        .btn-primary:disabled { 
            opacity: 0.5; 
            cursor: not-allowed; 
        }

        /* Toast */
        .toast {
            position: fixed;
            bottom: 24px;
            right: 24px;
            background: #0F172A;
            border: 1px solid #334155;
            color: #F8FAFC;
            padding: 12px 18px;
            border-radius: var(--radius-md);
            box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.3);
            display: flex;
            align-items: center;
            gap: 10px;
            transform: translateY(150%);
            opacity: 0;
            transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
            z-index: 1000;
            font-weight: 600;
            font-size: 12.5px;
        }
        .toast.error { 
            background: #7F1D1D; 
            border-color: #991B1B;
        }
        .toast.show { transform: translateY(0); opacity: 1; }
        .toast svg { width: 18px; height: 18px; color: #4ADE80; }
        .toast.error svg { color: #F87171; }
    </style>
</head>
<body>

    <!-- Integrated System Toolbar -->
    <header class="system-toolbar">
        <div class="toolbar-left">
            <div class="app-icon">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                    <rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect>
                    <path d="M7 11V7a5 5 0 0 1 10 0v4"></path>
                </svg>
            </div>
            <div class="toolbar-title-wrap">
                <div class="toolbar-title">CC-Guard Enterprise</div>
                <div class="toolbar-tag">OS-Level Read-Only Manager v2027.1</div>
            </div>
        </div>
        
        <div class="toolbar-right">
            <div class="search-wrapper">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                    <circle cx="11" cy="11" r="8"></circle>
                    <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
                </svg>
                <input type="text" id="searchInput" class="search-box" placeholder="Filter files or modules...">
            </div>
            
            <label class="global-toggle">
                <input type="checkbox" id="globalCheckAll" onchange="toggleGlobalCheckAll(this.checked)">
                <span>SELECT ALL</span>
            </label>
        </div>
    </header>

    <!-- Symmetrical 3-Column Studio Grid -->
    <main id="mainContainer" class="grid-area">
        <div class="col-stream" id="colLeft"></div>
        <div class="col-stream" id="colMid"></div>
        <div class="col-stream" id="colRight"></div>
    </main>
    
    <!-- OS Action Dock (Floating Bottom Bar) -->
    <div class="action-dock-container" id="actionBar">
        <div class="action-dock">
            <div class="dock-stats">
                <div class="dock-badge" id="actionCount">0 PENDING</div>
                <div class="dock-summary" id="actionDesc">Ready to apply changes</div>
            </div>
            <div class="dock-actions">
                <button class="btn btn-ghost" onclick="resetChanges()">DISCARD</button>
                <button class="btn btn-primary" onclick="applyChanges()" id="applyBtn">APPLY LOCKS</button>
            </div>
        </div>
    </div>
    
    <div id="toast" class="toast"></div>

    <script>
        let initialState = {}; 
        let currentState = {}; 
        let allData = [];
        
        async function loadData() {
            try {
                const response = await pywebview.api.get_data();
                if (response.error) {
                    showToast(response.error, true);
                    return;
                }
                allData = response.data;
                
                initialState = {};
                currentState = {};
                allData.forEach(group => {
                    group.files.forEach(f => {
                        if (f.exists) {
                            initialState[f.path] = f.locked;
                            currentState[f.path] = f.locked;
                        }
                    });
                });
                
                renderUI(allData);
                evaluateChanges();
                updateGlobalCheckboxState();
            } catch (e) {
                console.error(e);
            }
        }
        
        function renderUI(data, searchTerm = "") {
            const colLeft = document.getElementById('colLeft');
            const colMid = document.getElementById('colMid');
            const colRight = document.getElementById('colRight');
            
            colLeft.innerHTML = '';
            colMid.innerHTML = '';
            colRight.innerHTML = '';
            
            let hasResults = false;
            
            // Symmetrical distribution:
            // Col 1 (Left): FRONTEND-V2 (16 files -> stretch box to 100% height)
            // Col 2 (Middle): BANKING (3 files) + PAYROLL (13 files -> stretch box to bottom) = 16 files total
            // Col 3 (Right): CORE (2 files) + GL_ENGINE (1 file) + MIGRATIONS (1 file) + ROUTES (10 files -> stretch box to bottom) = 14 files total
            const col1Groups = ['FRONTEND-V2'];
            const col2Groups = ['BANKING', 'PAYROLL'];
            const col3Groups = ['CORE', 'GL_ENGINE', 'MIGRATIONS', 'ROUTES'];
            
            data.forEach((group, groupIdx) => {
                const filteredFiles = group.files.filter(f => 
                    f.filename.toLowerCase().includes(searchTerm.toLowerCase()) || 
                    f.path.toLowerCase().includes(searchTerm.toLowerCase())
                );
                
                if (filteredFiles.length === 0) return;
                hasResults = true;
                
                const existingFiles = filteredFiles.filter(f => f.exists);
                const isGroupAllChecked = existingFiles.length > 0 && existingFiles.every(f => currentState[f.path]);
                const lockedCount = existingFiles.filter(f => currentState[f.path]).length;
                
                const groupNameUpper = group.group.toUpperCase();
                
                // Determine if this box should stretch to align the bottom of the column symmetrically
                const isStretchBox = (
                    groupNameUpper === 'FRONTEND-V2' || 
                    groupNameUpper === 'PAYROLL' || 
                    groupNameUpper === 'ROUTES'
                );
                
                const groupEl = document.createElement('div');
                groupEl.className = `group-box ${isStretchBox ? 'stretch-box' : ''}`;
                
                groupEl.innerHTML = `
                    <div class="group-header">
                        <input type="checkbox" id="group-cb-${groupIdx}" 
                               ${isGroupAllChecked ? 'checked' : ''} 
                               ${existingFiles.length === 0 ? 'disabled' : ''}
                               onchange="toggleGroupCheckAll(${groupIdx}, this.checked)">
                        
                        <div class="group-icon">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                                <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"></path>
                            </svg>
                        </div>
                        <div class="group-title">${group.group}</div>
                        <div class="group-badge">${lockedCount}/${existingFiles.length} locked</div>
                    </div>
                    
                    <div class="file-list" id="group-list-${groupIdx}">
                        ${filteredFiles.map((f, fileIdx) => {
                            const isChanged = currentState[f.path] !== initialState[f.path];
                            const isLocked = currentState[f.path];
                            let badge = '';
                            if (!f.exists) {
                                badge = '<span class="status-badge missing">MISSING</span>';
                            } else if (isLocked) {
                                badge = '<span class="status-badge locked">LOCKED</span>';
                            } else {
                                badge = '<span class="status-badge unlocked">OPEN</span>';
                            }

                            return `
                                <div class="file-row ${!f.exists ? 'is-missing' : ''}">
                                    <label class="file-label">
                                        <input type="checkbox" class="${isChanged ? 'is-changed' : ''} file-cb-${groupIdx}" 
                                            ${isLocked ? 'checked' : ''} 
                                            ${!f.exists ? 'disabled' : ''}
                                            onchange="handleCheck(this, '${f.path.replace(/\\\\/g, '\\\\\\\\')}', ${groupIdx})">
                                        
                                        <div class="file-info">
                                            <div class="file-name" title="${f.filename}">${f.filename}</div>
                                            <div class="file-path" title="${f.path}">${f.path}</div>
                                        </div>
                                        
                                        ${badge}
                                    </label>
                                </div>
                            `;
                        }).join('')}
                    </div>
                `;
                
                if (col1Groups.includes(groupNameUpper)) {
                    colLeft.appendChild(groupEl);
                } else if (col2Groups.includes(groupNameUpper)) {
                    colMid.appendChild(groupEl);
                } else if (col3Groups.includes(groupNameUpper)) {
                    colRight.appendChild(groupEl);
                } else {
                    if (colLeft.children.length <= colMid.children.length) {
                        colLeft.appendChild(groupEl);
                    } else {
                        colMid.appendChild(groupEl);
                    }
                }
            });
            
            if (!hasResults) {
                colLeft.innerHTML = `
                    <div style="text-align:center; padding: 60px 20px; color:var(--text-muted); grid-column: 1 / -1;">
                        <h4 style="font-size:14px; font-weight:600; color:var(--text-primary);">No matching files</h4>
                        <p style="margin-top:4px; font-size:12px;">Try a different keyword or path filter.</p>
                    </div>`;
            }
        }
        
        window.handleCheck = function(cb, path, groupIdx) {
            currentState[path] = cb.checked;
            
            if (currentState[path] !== initialState[path]) {
                cb.classList.add('is-changed');
            } else {
                cb.classList.remove('is-changed');
            }
            
            updateGroupCheckboxState(groupIdx);
            updateGlobalCheckboxState();
            evaluateChanges();
            
            renderUI(allData, document.getElementById('searchInput').value);
        };

        window.toggleGroupCheckAll = function(groupIdx, checked) {
            const groupData = getGroupDataByIndex(groupIdx);
            if (!groupData) return;

            groupData.files.forEach(f => {
                if (f.exists) {
                    currentState[f.path] = checked;
                }
            });
            
            renderUI(allData, document.getElementById('searchInput').value);
            evaluateChanges();
            updateGlobalCheckboxState();
        };

        window.toggleGlobalCheckAll = function(checked) {
            for (let path in currentState) {
                currentState[path] = checked;
            }
            renderUI(allData, document.getElementById('searchInput').value);
            evaluateChanges();
        };

        function getGroupDataByIndex(index) {
            return allData[index];
        }

        function updateGroupCheckboxState(groupIdx) {
            const groupData = getGroupDataByIndex(groupIdx);
            if (!groupData) return;
            
            const existingFiles = groupData.files.filter(f => f.exists);
            if (existingFiles.length === 0) return;

            const allChecked = existingFiles.every(f => currentState[f.path]);
            const groupCb = document.getElementById(`group-cb-${groupIdx}`);
            if (groupCb) {
                groupCb.checked = allChecked;
            }
        }

        function updateGlobalCheckboxState() {
            const globalCb = document.getElementById('globalCheckAll');
            const allPaths = Object.keys(currentState);
            if (allPaths.length === 0) {
                globalCb.checked = false;
                return;
            }
            const allChecked = allPaths.every(path => currentState[path]);
            globalCb.checked = allChecked;
        }
        
        function evaluateChanges() {
            let changes = 0;
            let locks = 0;
            let unlocks = 0;
            
            for (let path in currentState) {
                if (currentState[path] !== initialState[path]) {
                    changes++;
                    if (currentState[path]) locks++;
                    else unlocks++;
                }
            }
            
            const actionBar = document.getElementById('actionBar');
            const countEl = document.getElementById('actionCount');
            const descEl = document.getElementById('actionDesc');
            
            if (changes > 0) {
                actionBar.classList.add('show');
                countEl.innerHTML = `${changes} PENDING`;
                descEl.innerHTML = `<span style="color:#4ADE80">${locks} Lock</span> &bull; <span style="color:#F87171">${unlocks} Unlock</span>`;
            } else {
                actionBar.classList.remove('show');
            }
        }
        
        window.resetChanges = function() {
            currentState = {...initialState};
            renderUI(allData, document.getElementById('searchInput').value);
            evaluateChanges();
            updateGlobalCheckboxState();
        };
        
        window.applyChanges = async function() {
            const btn = document.getElementById('applyBtn');
            btn.innerText = "APPLYING...";
            btn.disabled = true;
            
            const lockPaths = [];
            const unlockPaths = [];
            
            for (let path in currentState) {
                if (currentState[path] !== initialState[path]) {
                    if (currentState[path]) lockPaths.push(path);
                    else unlockPaths.push(path);
                }
            }
            
            try {
                const res = await pywebview.api.apply_batch(lockPaths, unlockPaths);
                if (res.success) {
                    showToast(res.message);
                    await loadData(); 
                } else {
                    showToast(res.message, true);
                }
            } catch (e) {
                showToast("System error occurred", true);
            }
            
            btn.innerText = "APPLY LOCKS";
            btn.disabled = false;
        };
        
        document.getElementById('searchInput').addEventListener('input', (e) => {
            renderUI(allData, e.target.value);
        });

        let toastTimeout;
        function showToast(message, isError = false) {
            const toast = document.getElementById('toast');
            let icon = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path><polyline points="22 4 12 14.01 9 11.01"></polyline></svg>`;
            if(isError) {
                icon = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><line x1="15" y1="9" x2="9" y2="15"></line><line x1="9" y1="9" x2="15" y2="15"></line></svg>`;
            }
            
            toast.innerHTML = `${icon}<span>${message}</span>`;
            if(isError) {
                toast.classList.add('error');
            } else {
                toast.classList.remove('error');
            }
            toast.classList.add('show');
            
            clearTimeout(toastTimeout);
            toastTimeout = setTimeout(() => {
                toast.classList.remove('show');
            }, 3000);
        }
        
        window.addEventListener('pywebviewready', function() {
            loadData();
        });
    </script>
</body>
</html>
"""

if __name__ == '__main__':
    api = LockApi(None)
    window = webview.create_window(
        'CC-Guard Enterprise — Attribute Manager', 
        html=HTML_CONTENT, 
        js_api=api,
        maximized=True,
        background_color='#F1F5F9',
        text_select=False
    )
    api.window = window
    webview.start()
