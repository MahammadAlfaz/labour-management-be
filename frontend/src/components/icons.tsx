import type { SVGProps } from 'react'

type IconProps = SVGProps<SVGSVGElement>

const base = {
  xmlns: 'http://www.w3.org/2000/svg',
  viewBox: '0 0 24 24',
  fill: 'none',
  stroke: 'currentColor',
  strokeWidth: 1.8,
  strokeLinecap: 'round' as const,
  strokeLinejoin: 'round' as const,
}

/** Construction mark: a safety helmet over a rising building. */
export function BrandLogo(props: IconProps) {
  return (
    <svg viewBox="0 0 40 40" fill="none" aria-label="Labour Management" {...props}>
      <rect width="40" height="40" rx="11" fill="currentColor" />
      <path d="M9 25.5h22M12.5 25.5v-7.2a1.5 1.5 0 0 1 1.5-1.5h3v8.7M23 25.5v-11a1.5 1.5 0 0 1 1.5-1.5h3a1.5 1.5 0 0 1 1.5 1.5v11" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M10.5 13.2c0-4 3.4-7.2 7.5-7.2s7.5 3.2 7.5 7.2H10.5ZM18 6v7.2M8.5 13.2h19" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

export function ClipboardIcon(props: IconProps) {
  return (
    <svg {...base} {...props}>
      <path d="M9 4.5h6a1 1 0 0 1 1 1V6h1.5A1.5 1.5 0 0 1 19 7.5v11A1.5 1.5 0 0 1 17.5 20h-11A1.5 1.5 0 0 1 5 18.5v-11A1.5 1.5 0 0 1 6.5 6H8v-.5a1 1 0 0 1 1-1Z" />
      <path d="M9 10h6M9 13.5h6M9 17h3.5" />
    </svg>
  )
}

export function UsersIcon(props: IconProps) {
  return (
    <svg {...base} {...props}>
      <circle cx="9" cy="8" r="3" />
      <path d="M3.5 19c0-3 2.5-5 5.5-5s5.5 2 5.5 5" />
      <circle cx="17" cy="9.5" r="2.25" />
      <path d="M15.5 13.7c2.3.3 4 2 4 4.3" />
    </svg>
  )
}

export function BuildingIcon(props: IconProps) {
  return (
    <svg {...base} {...props}>
      <path d="M5 20V6a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v14" />
      <path d="M13 11h4a1 1 0 0 1 1 1v8" />
      <path d="M3 20h18" />
      <path d="M7.5 8.5h1M7.5 11.5h1M7.5 14.5h1M10.5 8.5h1M10.5 11.5h1M10.5 14.5h1" />
    </svg>
  )
}

export function CashIcon(props: IconProps) {
  return (
    <svg {...base} {...props}>
      <rect x="3" y="6.5" width="18" height="11" rx="1.5" />
      <circle cx="12" cy="12" r="2.5" />
      <path d="M6.5 9v.01M17.5 15v.01" />
    </svg>
  )
}

export function MoreIcon(props: IconProps) {
  return (
    <svg {...base} {...props}>
      <circle cx="5" cy="12" r="1.4" fill="currentColor" stroke="none" />
      <circle cx="12" cy="12" r="1.4" fill="currentColor" stroke="none" />
      <circle cx="19" cy="12" r="1.4" fill="currentColor" stroke="none" />
    </svg>
  )
}

export function PlusIcon(props: IconProps) {
  return (
    <svg {...base} {...props}>
      <path d="M12 5v14M5 12h14" />
    </svg>
  )
}

export function SearchIcon(props: IconProps) {
  return (
    <svg {...base} {...props}>
      <circle cx="11" cy="11" r="6.5" />
      <path d="m20 20-3.5-3.5" />
    </svg>
  )
}

export function ChevronRightIcon(props: IconProps) {
  return (
    <svg {...base} {...props}>
      <path d="m9 5 7 7-7 7" />
    </svg>
  )
}

export function CloseIcon(props: IconProps) {
  return (
    <svg {...base} {...props}>
      <path d="m6 6 12 12M18 6 6 18" />
    </svg>
  )
}

export function CheckCircleIcon(props: IconProps) {
  return (
    <svg {...base} {...props}>
      <circle cx="12" cy="12" r="8.5" />
      <path d="m8.5 12.5 2.3 2.3L15.5 10" />
    </svg>
  )
}

export function AlertIcon(props: IconProps) {
  return (
    <svg {...base} {...props}>
      <path d="M12 4 3 20h18L12 4Z" />
      <path d="M12 10.5v3.2M12 16.7v.01" />
    </svg>
  )
}

export function RulerIcon(props: IconProps) {
  return (
    <svg {...base} {...props}>
      <rect x="3" y="8" width="18" height="8" rx="1.5" transform="rotate(-45 12 12)" />
      <path d="m8.5 10.5 1 1M11 8l1.5 1.5M13.5 5.5l1 1" />
    </svg>
  )
}

export function InboxIcon(props: IconProps) {
  return (
    <svg {...base} {...props}>
      <path d="M4 12h4l1.5 3h5L16 12h4" />
      <path d="M5.5 6h13L20 12v6a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1v-6L5.5 6Z" />
    </svg>
  )
}

export function ChatIcon(props: IconProps) {
  return (
    <svg {...base} {...props}>
      <path d="M4 5.5h16a1 1 0 0 1 1 1V15a1 1 0 0 1-1 1H9l-4.5 4v-4H4a1 1 0 0 1-1-1V6.5a1 1 0 0 1 1-1Z" />
      <path d="M8 10h8M8 13h5" />
    </svg>
  )
}

export function SparkleIcon(props: IconProps) {
  return (
    <svg {...base} {...props}>
      <path d="M12 3v5M12 16v5M3 12h5M16 12h5M5.6 5.6l3.2 3.2M15.2 15.2l3.2 3.2M18.4 5.6l-3.2 3.2M8.8 15.2l-3.2 3.2" />
    </svg>
  )
}

export function ChartIcon(props: IconProps) {
  return (
    <svg {...base} {...props}>
      <path d="M4 20V10M10 20V4M16 20v-7M4 20h16" />
    </svg>
  )
}

export function HouseIcon(props: IconProps) {
  return (
    <svg {...base} {...props}>
      <path d="M4 11.5 12 4l8 7.5" />
      <path d="M6 10v9a1 1 0 0 0 1 1h10a1 1 0 0 0 1-1v-9" />
      <path d="M10 20v-5.5h4V20" />
    </svg>
  )
}

/** Structural material: a running-bond brick stack. */
export function MaterialIcon(props: IconProps) {
  return (
    <svg {...base} {...props}>
      <rect x="3" y="13.5" width="7" height="5" rx="0.5" />
      <rect x="10" y="13.5" width="7" height="5" rx="0.5" />
      <rect x="17" y="13.5" width="4" height="5" rx="0.5" />
      <rect x="3" y="8.5" width="4" height="5" rx="0.5" />
      <rect x="7" y="8.5" width="7" height="5" rx="0.5" />
      <rect x="14" y="8.5" width="7" height="5" rx="0.5" />
    </svg>
  )
}

/** Electrical & plumbing: a wrench. */
export function WrenchIcon(props: IconProps) {
  return (
    <svg {...base} {...props}>
      <path d="M21 7.3a4.5 4.5 0 0 1-6.1 4.2L7.3 19a2 2 0 0 1-2.8-2.8l7.5-7.6A4.5 4.5 0 0 1 18.2 3l-3 3 1.8 1.8 3-3c.6.9 1 1.9 1 3.1Z" />
    </svg>
  )
}

/** Finishing: a paint roller. */
export function PaintRollerIcon(props: IconProps) {
  return (
    <svg {...base} {...props}>
      <rect x="3" y="4" width="14" height="6" rx="1.5" />
      <path d="M8 10v3" />
      <path d="M8 13h5a1 1 0 0 1 1 1v6" />
    </svg>
  )
}

/** Generic fallback for a custom category. */
export function TagIcon(props: IconProps) {
  return (
    <svg {...base} {...props}>
      <path d="M12.5 3.5 20 11a2 2 0 0 1 0 2.8l-6.2 6.2a2 2 0 0 1-2.8 0L3.5 12.5V5a1.5 1.5 0 0 1 1.5-1.5h7.5Z" />
      <circle cx="8" cy="8.5" r="1.3" fill="currentColor" stroke="none" />
    </svg>
  )
}
