import os

files = [
    "core/numbering.py",
    "migrations/runner.py",
    "payroll/routes/payroll_api_router.py",
    "payroll/repositories/employee_repo.py",
    "payroll/repositories/worker_repo.py",
    "payroll/repositories/group_repo.py",
    "payroll/repositories/member_repo.py",
    "routes/partner_api.py",
    "routes/project_api.py",
    "frontend-v2/src/pages/WorkersPage.jsx",
    "frontend-v2/src/pages/LaborGroupsPage.jsx",
    "frontend-v2/src/pages/EmployeesPage.jsx",
    "frontend-v2/src/pages/VendorsPage.jsx",
    "frontend-v2/src/pages/ClientsProjectsPage.jsx"
]

header_py = """# =======================================================================
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# This file is physically locked. Editing will cause Permission Denied.
# =======================================================================
"""

header_js = """// =======================================================================
// [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
// This file is physically locked. Editing will cause Permission Denied.
// =======================================================================
"""

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

for f in files:
    f_path = os.path.join(BASE_DIR, f.replace('/', '\\'))
    if not os.path.exists(f_path):
        print(f"Skip (not found): {f_path}")
        continue
    
    # Buka Kunci
    os.system(f'attrib -r "{f_path}"')
    
    with open(f_path, 'r', encoding='utf-8') as file:
        content = file.read()
        
    if "[FULL FROZEN FILE]" not in content:
        head = header_js if f.endswith('.jsx') else header_py
        with open(f_path, 'w', encoding='utf-8') as file:
            file.write(head + content)
        print(f"Berhasil menyuntikkan peringatan ke: {f}")
    else:
        print(f"Peringatan sudah ada di: {f}")
        
    # Kunci Kembali
    os.system(f'attrib +r "{f_path}"')

print("Proses penyuntikan selesai!")
