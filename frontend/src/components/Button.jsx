import { Link } from 'react-router-dom'

export default function Button({ children, to, variant = '', className = '', ...props }) {
  const classes = `button ${variant} ${className}`
  return to
    ? <Link className={classes} to={to} {...props}>{children}</Link>
    : <button className={classes} {...props}>{children}</button>
}
