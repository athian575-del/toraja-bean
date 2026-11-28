import { useAuth } from '../../context/AuthContext';

export default function TabsNav({ activeTab, onTabChange }) {
  const { user } = useAuth();
  const isReserved = user?.role === 'owner' || user?.role === 'admin';

  // Tab "User & Template" butuh izin LIHAT modul 'admin' (backend
  // GET /api/admin/users dijaga require_module_view('admin')): reserved
  // bypass via '*', template dengan admin.view boleh melihat daftar
  // bawahannya, sisanya tab disembunyikan agar tidak berujung 403.
  const effPerms = user?.effective_permissions;
  const canViewUsers =
    isReserved ||
    effPerms === '*' ||
    (!!effPerms && typeof effPerms === 'object' &&
      Array.isArray(effPerms.admin) && effPerms.admin.includes('view'));

  const tabs = [
    { id: 'profile', label: 'Profil Perusahaan', icon: '🏢' },
    { id: 'accounting', label: 'Akuntansi & Pajak', icon: '⚖️' },
    { id: 'numbering', label: 'Penomoran Otomatis', icon: '🔢' },
    { id: 'database', label: 'Database', icon: '💽' },
    ...(isReserved ? [{ id: 'modules', label: 'Registry Modul', icon: '🧩' }] : []),
    ...(canViewUsers ? [{ id: 'users', label: 'User & Template', icon: '👥' }] : []),
  ];

  return (
    <div className="mb-8 border-b border-gray-200 dark:border-gray-800">
      <div className="flex space-x-6 overflow-x-auto hide-scrollbar">
        {tabs.map((tab) => {
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => onTabChange(tab.id)}
              className={`flex items-center px-2 py-3 text-sm font-medium transition-colors whitespace-nowrap border-b-2 -mb-px ${
                isActive 
                  ? 'text-blue-600 dark:text-blue-400 border-blue-600 dark:border-blue-400' 
                  : 'text-gray-500 dark:text-gray-400 border-transparent hover:text-gray-800 dark:hover:text-gray-200 hover:border-gray-300 dark:hover:border-gray-700'
              }`}
            >
              <span className={`mr-2 ${isActive ? 'opacity-100' : 'opacity-70 group-hover:opacity-100'}`}>
                {tab.icon}
              </span>
              {tab.label}
            </button>
          );
        })}
      </div>
    </div>
  );
}
