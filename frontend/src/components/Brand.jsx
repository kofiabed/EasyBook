import { Link } from 'react-router-dom'

export default function Brand({ light = false }) {
  return <Link className={`brand ${light ? 'brand-light' : ''}`} to="/">
    <span className="brand-mark">E</span>
    easybook<span className="brand-dot">.</span>
  </Link>
}
