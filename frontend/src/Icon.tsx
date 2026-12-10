const paths = {
  laptop: 'M3.5 3.5h17v14h-17z M1 20h22',
  post: 'm15 5 4 4 M3 21l4.8-1.1L21 6.7a2.8 2.8 0 0 0-4-4L3.9 16z',
  candidates: 'M14 20v-1.6a4.6 4.6 0 0 0-4.6-4.6H7a4.6 4.6 0 0 0-4.6 4.6V20z M11.6 7.1a3.5 3.5 0 1 1-7 0 3.5 3.5 0 0 1 7 0z M15 4a3.4 3.4 0 1 1 0 6.8 M16.5 13.8a5 5 0 0 1 5 5V20h-4',
  matches: 'm2 8 3-4 4 1 4-1 6 1.7L22 10l-2 3-1.8-1.2 M5 6l-3 5 3 3 M9 6l-2 2.4a1.7 1.7 0 0 0 2.5 2.3l2.2-2.1 7 5.4a1.6 1.6 0 0 1-2 2.5L13 13.7 M16.5 16.3a1.6 1.6 0 0 1-2.4 2l-3.3-2.5 M13.4 18a1.5 1.5 0 0 1-2.4 1.5l-5.3-4.1',
  down: 'm6 9 6 6 6-6',
}

export function Icon({ name }: { name: keyof typeof paths }) {
  return <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d={paths[name]} /></svg>
}
