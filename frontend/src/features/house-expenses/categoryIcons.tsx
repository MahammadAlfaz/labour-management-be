import { createElement, type ComponentType, type SVGProps } from 'react'
import { MaterialIcon, PaintRollerIcon, TagIcon, UsersIcon, WrenchIcon } from '../../components/icons'

const CATEGORY_ICONS: Record<string, ComponentType<SVGProps<SVGSVGElement>>> = {
  'Structural material': MaterialIcon,
  'Electrical & plumbing': WrenchIcon,
  Finishing: PaintRollerIcon,
  'Labour & transport': UsersIcon,
}

/** Picks the right icon for a category, falling back to a generic tag for
 * a custom one. Uses createElement rather than a `<Icon />` JSX tag, since
 * the icon component is chosen dynamically per render -- a capitalized
 * variable used as a JSX tag reads (to tooling, and to a reader) like a
 * fresh component type, which isn't what's happening here. */
export function CategoryIcon({ category, className }: { category: string; className?: string }) {
  return createElement(CATEGORY_ICONS[category] ?? TagIcon, { className })
}
