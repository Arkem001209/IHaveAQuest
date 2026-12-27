import { ICONS, SCENES, type Rect } from './art-data'

export const COLOURS = {
  ink: '#4A0A24',
  pink: '#FFB3C7',
  red: '#F0442B',
  blue: '#2F4BD8',
  yellow: '#FFC62B',
  white: '#FFFDFB',
  teal: '#1E9E8B',
}

const GLYPHS = {
  ...ICONS,
  quest: [
    '.KKKKKKKK.',
    'K........K',
    'K...KK...K',
    'K...KK...K',
    'K...KK...K',
    'K...KK...K',
    'K........K',
    'K...KK...K',
    'K........K',
    '.KKKKKKKK.',
  ],
  back: [
    '....K.....',
    '...KK.....',
    '..KK......',
    '.KKKKKKKKK',
    'KKKKKKKKKK',
    '.KKKKKKKKK',
    '..KK......',
    '...KK.....',
    '....K.....',
  ],
  locate: [
    '.....K.....',
    '.....K.....',
    '...KKKKK...',
    '..K.....K..',
    '..K..K..K..',
    'KKK.KKK.KKK',
    '..K..K..K..',
    '..K.....K..',
    '...KKKKK...',
    '.....K.....',
    '.....K.....',
  ],
  stickers: [
    'KKKKKKKKKKK',
    'K.........K',
    'K.K.....K.K',
    'K.........K',
    'K....K....K',
    'K...KKK...K',
    'K..KKKKK..K',
    'K.KKKKKKK.K',
    'K.........K',
    'KKKKKKKKKKK',
  ],
  crown: ['K..K..K', 'KK.K.KK', 'KKKKKKK', 'KKKKKKK'],
} as const

export type Glyph = keyof typeof GLYPHS

/** Joins neighbouring pixels of one letter into wide rectangles. */
export function toRects(rows: readonly string[], palette: Record<string, string>): Rect[] {
  const rects: Rect[] = []
  rows.forEach((row, y) => {
    for (const run of row.matchAll(/(.)\1*/g)) {
      const colour = palette[run[1]!]
      if (colour) rects.push([run.index, y, run[0].length, 1, colour])
    }
  })
  return rects
}

export function glyph(name: Glyph, colour: string) {
  const rows = GLYPHS[name]
  return { width: rows[0].length, height: rows.length, rects: toRects(rows, { K: colour }) }
}

const HERO = [
  '....HHHHHH....',
  '...HHHHHHHH...',
  '..HHHHHHHHHH..',
  '..HHFFFFFFHH..',
  '..HFFFFFFFFH..',
  '..HFEFFFFEFH..',
  '..HFEFFFFEFH..',
  '..HHFFFFFFHH..',
  '...HHHHHHHH...',
  '..DHHBBBBHHD..',
  '.DDHHHBBHHHDD.',
  '.FDHHHHHHHHDF.',
  '...HHHHHHHH...',
  '...KKK..KKK...',
  '...KKK..KKK...',
]

export function hero(seat: 1 | 2): Rect[] {
  const [hood, shade] = seat === 1 ? [COLOURS.red, '#B82A15'] : [COLOURS.blue, '#1C30A0']
  return toRects(HERO, {
    H: hood!,
    D: shade!,
    F: '#F6C9A0',
    E: COLOURS.ink,
    B: COLOURS.white,
    K: '#4B3560',
  })
}

const HEART = [
  '.KKK...KKK.',
  'KHHHK.KHHHK',
  'KHLHHKHHHHK',
  'KHLHHHHHHHK',
  'KHHHHHHHHHK',
  '.KHHHHHHHK.',
  '..KHHHHHK..',
  '...KHHHK...',
  '....KHK....',
  '.....K.....',
]

export const heart = (sent: boolean): Rect[] =>
  toRects(HEART, {
    K: COLOURS.ink,
    H: sent ? COLOURS.red : COLOURS.white,
    L: sent ? COLOURS.pink : '#FFDDE6',
  })

const QUEST_SCENE: Rect[] = [
  [0, 0, 48, 36, '#8EA2FF'],
  [0, 28, 48, 8, '#6F86FF'],
  [11, 5, 26, 26, COLOURS.ink],
  [12, 6, 24, 24, '#FFE9A8'],
  [9, 4, 30, 5, COLOURS.ink],
  [10, 5, 28, 3, COLOURS.yellow],
  [9, 28, 30, 5, COLOURS.ink],
  [10, 29, 28, 3, COLOURS.yellow],
  [22, 11, 4, 9, COLOURS.red],
  [22, 22, 4, 4, COLOURS.red],
]

// The first match wins, so the more particular words come first.
const PICTURES: [RegExp, Glyph, string][] = [
  [/\b(parcel|package|post|deliver\w*|mail|collect)\b/, 'parcel', 'parcel'],
  [/\b(books?|library|read)\b(?! (a|the|our|us|in)\b)/, 'books', 'books'],
  [/\b(flights?|planes?|airport|holiday|trip|travel|weekend away|hotel)\b/, 'plane', 'plane'],
  [/\b(films?|movies?|cinema|watch|tv|show)\b/, 'film', 'film'],
  [/\b(picnic|park|garden|beach|walk|hike|plants?)\b/, 'picnic', 'picnic'],
  [/\b(fix|repair|build|hang|shelf|shelves|screw|paint|assemble|drill)\b/, 'fix', 'shelf'],
  [
    /\b(bins?|rubbish|trash|recycling|clean|tidy|vacuum|laundry|wash|mop|dishes)\b/,
    'chore',
    'bins',
  ],
  [/\b(cook|dinner|lunch|breakfast|bake|make|recipe|pasta|carbonara|cake)\b/, 'cook', 'cook'],
  [
    /\b(get|buy|milk|bread|shops?|shopping|grocer\w*|supermarket|pick up|food|coffee)\b/,
    'fetch',
    'milk',
  ],
]

/** Picks a quest's icon and picture from the words in its title. */
export function pictureFor(title: string): { icon: Glyph; scene: readonly Rect[] } {
  const words = title.toLowerCase()
  const match = PICTURES.find(([pattern]) => pattern.test(words))
  return match
    ? { icon: match[1], scene: SCENES[match[2]]! }
    : { icon: 'quest', scene: QUEST_SCENE }
}
