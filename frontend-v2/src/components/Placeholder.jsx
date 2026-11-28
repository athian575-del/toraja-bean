export default function Placeholder({ moduleName, moduleCode }) {
  return (
    <div className="flex items-center justify-center h-full text-muted gap-2">
      <span className="font-mono-num">{moduleCode}</span>
      <span>—</span>
      <span>{moduleName}</span>
      <span>—</span>
      <span>Under Construction</span>
    </div>
  );
}
