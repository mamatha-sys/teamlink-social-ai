/** Line icons on a 24 by 24 grid. They only decorate: a word always stands beside them. */
const PATHS = {
  home: "M3 11l9-7 9 7M5 9.5V20h5v-6h4v6h5V9.5",
  campaign: "M4 10v4l3 .5L9 20h3l-1.5-5L20 18V6L7 10H4zM20 10.5a2 2 0 010 3",
  content: "M4 5h16v14H4zM4 15l4.5-4.5 4 4 2.5-2.5 5 5M15.5 9h.01",
  calendar: "M4 6h16v14H4zM4 10h16M8 3v5M16 3v5",
  approve: "M12 3a9 9 0 100 18 9 9 0 000-18zM8 12.5l2.8 2.8L16.5 9.5",
  schedule: "M12 3a9 9 0 100 18 9 9 0 000-18zM12 7.5V12l3.2 2",
  results: "M4 20h16M7 20v-7M12 20V6M17 20v-10",
  costs: "M7 5h10M7 9h10M15 5c0 5-3 7-8 7l7 8",
  brands: "M4 4h8l8 8-8 8-8-8zM8 8h.01",
  accounts: "M9.5 14.5l5-5M8 11l-2.5 2.5a3.5 3.5 0 005 5L13 16M11 8l2.5-2.5a3.5 3.5 0 015 5L16 13",
  system: "M4 5h16v5H4zM4 14h16v5H4zM7.5 7.5h.01M7.5 16.5h.01",
  person: "M12 12a4 4 0 100-8 4 4 0 000 8zM4.5 20c1-4 4-5.5 7.5-5.5s6.5 1.5 7.5 5.5",
  plus: "M12 5v14M5 12h14",
  menu: "M4 7h16M4 12h16M4 17h16",
  close: "M6 6l12 12M18 6L6 18",
  left: "M14.5 5.5L8 12l6.5 6.5",
  right: "M9.5 5.5L16 12l-6.5 6.5",
  check: "M5 12.5l4.5 4.5L19 7.5",
  warning: "M12 4l9 16H3zM12 10v4.5M12 17.2h.01",
  logout: "M14 4H5v16h9M10 12h11M17.5 8.5L21 12l-3.5 3.5",
  search: "M11 4a7 7 0 100 14 7 7 0 000-14zM16 16l4.5 4.5",
  play: "M8 5.5v13l10.5-6.5z",
  text: "M5 6h14M5 11h14M5 16h9",
} as const;

export type IconName = keyof typeof PATHS;

export function Icon({ name, size = 20 }: { name: IconName; size?: number }) {
  return (
    <svg
      className="icon"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={PATHS[name]} />
    </svg>
  );
}
