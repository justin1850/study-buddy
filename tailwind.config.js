/** @type {import('tailwindcss').Config} */
module.exports = {
    content: [
      './src/**/*.{html,js}',
      './templates/login.j2',
      './templates/profile.j2',
      './templates/rooms.j2',
      './templates/chat_room.j2'
    ],
  
    // content: ["*"],
    theme: {
      // colors: {
      //   // 'blue': '#1fb6ff',
      //   // 'dark-blue': '#143b78',
      //   // "light-blue": '#94c1ff',
      //   // 'purple': '#7e5bef',
      //   // 'pink': '#ff49db',
      //   // 'orange': '#ff7849',
      //   // 'green': '#13ce66',
      //   // 'yellow': '#ffc82c',
      //   // 'gray-dark': '#273444',
      //   // 'gray': '#8492a6',
      //   // 'gray-light': '#d3dce6',
      //   // 'off-white': '#fffef2',
      //   // 'white': 'fcfcfc',
      //   // 'black': '050505'
      // },
      // fontFamily: {
      //   sans: ['graphik', 'sans'],
      //   serif: ['Merriweather', 'serif'],
      //   cursive: ['cursive', 'serif'],
      //   testtest: ['cursive'],
      // },
  
      extend: {
        spacing: {
          '8xl': '96rem',
          '9xl': '128rem',
        },
        borderRadius: {
          '4xl': '2rem',
        },
    },
    plugins: [],
    }
  }
  
  