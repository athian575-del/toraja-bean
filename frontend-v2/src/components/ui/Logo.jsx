
export default function Logo({ 
  variant = 'master', // 'master' | 'black' | 'white' | 'color'
  type = 'full', // 'icon' | 'full' | 'horizontal'
  size = 64, // Default size for 'full' logo. For 'icon' maybe 24.
  className = '',
  brandName = 'PERON',
  brandTagline = 'Ruang Yang Memeluk Perjalanan',
  color, // Optional custom override
  logoUrl // URL logo khusus (default ke /favicon.svg untuk logo aplikasi)
}) {
  // Map variant to actual colors
  const getFillColor = () => {
    if (color) return color;
    switch (variant) {
      case 'white': return '#ffffff';
      case 'black': return '#1C1C1C'; // using var(--color-text)
      case 'master':
      case 'color':
      default: return 'var(--color-primary, #1F3D36)'; // PERON Green
    }
  };

  const fill = getFillColor();
  const effectiveSrc = logoUrl || "/favicon.svg";

  const svgIcon = (
    <img 
      src={effectiveSrc}
      alt="Logo"
      width={type === 'icon' ? size : size * 0.8} 
      height={type === 'icon' ? size : size * 0.8} 
      className={type === 'icon' ? className : ''}
      style={{ flexShrink: 0, objectFit: 'contain' }}
      onError={(e) => { 
        if (e.target.src !== window.location.origin + "/favicon.svg" && e.target.getAttribute('src') !== "/favicon.svg") {
          e.target.src = "/favicon.svg";
        } else {
          e.target.style.display = 'none';
        }
      }}
    />
  );

  if (type === 'icon') {
    return svgIcon;
  }

  if (type === 'horizontal') {
    return (
      <div className={`flex items-center gap-4 ${className}`}>
        {svgIcon}
        <div className="flex flex-col justify-center">
          <span 
            style={{ 
              color: fill, 
              fontSize: size * 0.35, 
              fontWeight: 700, 
              letterSpacing: '0.2em',
              lineHeight: 1
            }}
          >
            {brandName}
          </span>
          <span 
            style={{ 
              color: variant === 'white' ? 'rgba(255,255,255,0.7)' : 'var(--color-muted, #6E6A63)',
              fontSize: size * 0.12,
              fontWeight: 600,
              letterSpacing: '0.05em',
              marginTop: '4px',
              textTransform: 'uppercase'
            }}
          >
            {brandTagline}
          </span>
        </div>
      </div>
    );
  }

  // Default: 'full' (Vertical logo layout as shown in the brand guide)
  return (
    <div className={`flex flex-col items-center justify-center ${className}`}>
      {svgIcon}
      <div className="flex flex-col items-center" style={{ marginTop: size * 0.15 }}>
        <span 
          style={{ 
            color: fill, 
            fontSize: size * 0.35, 
            fontWeight: 800, 
            letterSpacing: '0.35em',
            marginRight: '-0.35em', // optical alignment for letter spacing
            lineHeight: 1
          }}
        >
          {brandName}
        </span>
        <span 
          style={{ 
            color: variant === 'white' ? 'rgba(255,255,255,0.7)' : 'var(--color-muted, #6E6A63)',
            fontSize: size * 0.1,
            fontWeight: 600,
            letterSpacing: '0.08em',
            marginTop: size * 0.1,
            textTransform: 'uppercase',
            textAlign: 'center'
          }}
        >
          {brandTagline}
        </span>
      </div>
    </div>
  );
}
