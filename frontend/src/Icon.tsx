const paths = {
  home: 'm3 10 9-7 9 7v10h-6v-6H9v6H3z',
  thumbUp: 'M7 10H3v11h4V10l3.5-4L12 2c2.3 0 3.2 1.7 2.8 3.7L14 9h5.4a2 2 0 0 1 2 2.4l-1.7 8a2 2 0 0 1-2 1.6H7',
  plus: 'M12 4v16M4 12h16',
  account: 'M16 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0zM4 21v-1a5 5 0 0 1 5-5h6a5 5 0 0 1 5 5v1',
  close: 'm6 6 12 12M18 6 6 18',
  send: 'M2 10 22 2l-7 20-4.5-8.5z M10.5 13.5 22 2',
  book: 'M5 3h14a1 1 0 0 1 1 1v16a1 1 0 0 1-1 1H5z M3 7h4M3 12h4M3 17h4M11 8h5M11 12h4',
  trash: 'M3 6h18M6 6l1 14a1 1 0 0 0 1 1h8a1 1 0 0 0 1-1l1-14M9 6V3h6v3M10 10v7M14 10v7',
  chat: 'M12 3a9 8 0 1 1-4 15.2L3 21l1.4-5.7A9 8 0 0 1 12 3ZM8 11h.1m3.9 0h.1m3.9 0h.1',
  post: 'm15 5 4 4 M3 21l4.8-1.1L21 6.7a2.8 2.8 0 0 0-4-4L3.9 16z',
  candidates: 'M14 20v-1.6a4.6 4.6 0 0 0-4.6-4.6H7a4.6 4.6 0 0 0-4.6 4.6V20z M11.6 7.1a3.5 3.5 0 1 1-7 0 3.5 3.5 0 0 1 7 0z M15 4a3.4 3.4 0 1 1 0 6.8 M16.5 13.8a5 5 0 0 1 5 5V20h-4',
  received: 'M20.8 8.6c0 4.6-8.8 10.4-8.8 10.4S3.2 13.2 3.2 8.6a4.5 4.5 0 0 1 8.8-1.4 4.5 4.5 0 0 1 8.8 1.4Z',
  matches: 'm2 8 3-4 4 1 4-1 6 1.7L22 10l-2 3-1.8-1.2 M5 6l-3 5 3 3 M9 6l-2 2.4a1.7 1.7 0 0 0 2.5 2.3l2.2-2.1 7 5.4a1.6 1.6 0 0 1-2 2.5L13 13.7 M16.5 16.3a1.6 1.6 0 0 1-2.4 2l-3.3-2.5 M13.4 18a1.5 1.5 0 0 1-2.4 1.5l-5.3-4.1',
  down: 'm6 9 6 6 6-6',
}

export function Icon({ name }: { name: keyof typeof paths }) {
  return <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d={paths[name]} /></svg>
}
