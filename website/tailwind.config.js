/** @type {import('tailwindcss').Config} */
export default {
    content: [
        "./index.html",
        "./src/**/*.{js,ts,jsx,tsx}",
    ],
    theme: {
        extend: {
            colors: {
                cosmic: {
                    dark: "#030305",
                    card: "#0a0a0c",
                    border: "rgba(255, 255, 255, 0.08)",
                },
                accent: {
                    DEFAULT: "#00e0ff",
                    glow: "rgba(0, 224, 255, 0.4)",
                },
                gold: {
                    DEFAULT: "#f59e0b",
                    glow: "rgba(245, 158, 11, 0.4)",
                }
            },
            fontFamily: {
                sans: ['"Plus Jakarta Sans"', 'sans-serif'],
                display: ['"Space Grotesk"', 'sans-serif'],
            },
            animation: {
                'float': 'float 6s ease-in-out infinite',
                'pulse-glow': 'pulse-glow 4s ease-in-out infinite',
            },
            keyframes: {
                float: {
                    '0%, 100%': { transform: 'translateY(0)' },
                    '50%': { transform: 'translateY(-20px)' },
                },
                'pulse-glow': {
                    '0%, 100%': { opacity: 0.5, transform: 'scale(1)' },
                    '50%': { opacity: 1, transform: 'scale(1.05)' },
                }
            }
        },
    },
    plugins: [],
}
