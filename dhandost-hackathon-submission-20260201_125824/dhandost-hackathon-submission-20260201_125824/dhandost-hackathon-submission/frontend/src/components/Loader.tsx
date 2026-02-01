import styles from './Loader.module.css';

export type LoaderVariant = 
  | 'circular' 
  | 'classic' 
  | 'pulse' 
  | 'pulse-dot' 
  | 'dots' 
  | 'typing' 
  | 'wave' 
  | 'bars' 
  | 'terminal' 
  | 'text-blink' 
  | 'text-shimmer' 
  | 'loading-dots';

export type LoaderSize = 'sm' | 'md' | 'lg';

interface LoaderProps {
  variant?: LoaderVariant;
  size?: LoaderSize;
  text?: string;
  className?: string;
}

export function Loader({ 
  variant = 'circular', 
  size = 'md', 
  text = '', 
  className = '' 
}: LoaderProps) {
  const renderLoader = () => {
    switch (variant) {
      case 'circular':
        return (
          <div className={`${styles.loaderCircular} ${styles[size]}`}>
            <svg viewBox="0 0 24 24" className={styles.spinner}>
              <circle 
                cx="12" 
                cy="12" 
                r="10" 
                fill="none" 
                strokeWidth="2"
                className={styles.spinnerCircle}
              />
            </svg>
          </div>
        );

      case 'dots':
      case 'loading-dots':
        return (
          <div className={`${styles.loaderDots} ${styles[size]}`}>
            <span></span>
            <span></span>
            <span></span>
          </div>
        );

      case 'typing':
        return (
          <div className={`${styles.loaderTyping} ${styles[size]}`}>
            <span></span>
            <span></span>
            <span></span>
          </div>
        );

      case 'wave':
        return (
          <div className={`${styles.loaderWave} ${styles[size]}`}>
            <span></span>
            <span></span>
            <span></span>
            <span></span>
            <span></span>
          </div>
        );

      case 'bars':
        return (
          <div className={`${styles.loaderBars} ${styles[size]}`}>
            <span></span>
            <span></span>
            <span></span>
            <span></span>
          </div>
        );

      case 'pulse':
        return (
          <div className={`${styles.loaderPulse} ${styles[size]}`}>
            <span></span>
          </div>
        );

      case 'pulse-dot':
        return (
          <div className={`${styles.loaderPulseDot} ${styles[size]}`}>
            <span></span>
          </div>
        );

      case 'text-blink':
        return (
          <div className={`${styles.loaderTextBlink} ${styles[size]}`}>
            {text || 'Loading'}
          </div>
        );

      case 'text-shimmer':
        return (
          <div className={`${styles.loaderTextShimmer} ${styles[size]}`}>
            {text || 'Loading'}
          </div>
        );

      case 'terminal':
        return (
          <div className={`${styles.loaderTerminal} ${styles[size]}`}>
            <span>{text || 'Loading'}</span>
            <span className={styles.cursor}></span>
          </div>
        );

      default:
        return (
          <div className={`${styles.loaderCircular} ${styles[size]}`}>
            <svg viewBox="0 0 24 24" className={styles.spinner}>
              <circle 
                cx="12" 
                cy="12" 
                r="10" 
                fill="none" 
                strokeWidth="2"
                className={styles.spinnerCircle}
              />
            </svg>
          </div>
        );
    }
  };

  return (
    <div className={`${styles.loaderContainer} ${className}`}>
      {renderLoader()}
    </div>
  );
}
