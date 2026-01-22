import React, { InputHTMLAttributes, forwardRef } from 'react';
import './Input.css';

interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  fullWidth?: boolean;
  helperText?: string;
  startIcon?: React.ReactNode;
  endIcon?: React.ReactNode;
}

const Input = forwardRef<HTMLInputElement, InputProps>(({
  label,
  error,
  fullWidth = false,
  helperText,
  startIcon,
  endIcon,
  className = '',
  ...props
}, ref) => {
  const inputClasses = [
    'input-field',
    error ? 'input-error' : '',
    fullWidth ? 'input-full-width' : '',
    startIcon ? 'input-with-start-icon' : '',
    endIcon ? 'input-with-end-icon' : '',
    className
  ].filter(Boolean).join(' ');

  return (
    <div className={`input-container ${fullWidth ? 'full-width' : ''}`}>
      {label && <label className="input-label">{label}</label>}
      <div className="input-wrapper">
        {startIcon && <span className="input-start-icon">{startIcon}</span>}
        <input ref={ref} className={inputClasses} {...props} />
        {endIcon && <span className="input-end-icon">{endIcon}</span>}
      </div>
      {error && <span className="input-error-text">{error}</span>}
      {helperText && !error && <span className="input-helper-text">{helperText}</span>}
    </div>
  );
});

Input.displayName = 'Input';

export default Input;