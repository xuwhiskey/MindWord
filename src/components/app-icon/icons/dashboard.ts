import { h } from 'vue'
export default {
  'app-dashboard': {
    iconReader: () => {
      return h('i', [
        h(
          'svg',
          {
            viewBox: '0 0 24 24',
            version: '1.1',
            xmlns: 'http://www.w3.org/2000/svg',
          },
          [
            h('path', {
              d: 'M3 13h8V3H3v10zm0 8h8v-6H3v6zm10 0h8V11h-8v10zm0-18v6h8V3h-8z',
              fill: 'currentColor',
            }),
          ],
        ),
      ])
    },
  },
  'app-home': {
    iconReader: () => {
      return h('i', [
        h(
          'svg',
          {
            viewBox: '0 0 24 24',
            version: '1.1',
            xmlns: 'http://www.w3.org/2000/svg',
          },
          [
            h('path', {
              d: 'M12 2.1L1 12h3v9h6v-6h4v6h6v-9h3L12 2.1zM12 4.7l7 6.3v8h-2v-6h-8v6H7v-8l5-4.3z',
              fill: 'currentColor',
            }),
          ],
        ),
      ])
    },
  },
} 