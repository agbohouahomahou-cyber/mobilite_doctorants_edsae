module.exports = {
  content: [
    './templates/**/*.html',
    './**/templates/**/*.html'
  ],
  theme: {
    extend: {
      colors: {
        forest: {
          DEFAULT: '#1B4332',
          dark: '#12301F',
          mid: '#2D6A4F',
          soft: '#74C69D'
        },
        cream: '#F8F7F2',
        ink: '#1B1F1D',
        slate2: '#5C6B62',
        line: '#E4E4DC',
        gold: '#C9A227'
      },
      fontFamily: {
        display: ['"Playfair Display"', 'serif'],
        body: ['Inter', 'sans-serif'],
        mono: ['"DM Mono"', 'monospace']
      }
    }
  },
  plugins: [],
}
