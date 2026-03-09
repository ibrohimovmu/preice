import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Zap,
  Shield,
  Smartphone,
  Gamepad2,
  Star,
  Send,
  ChevronRight,
  Menu,
  X,
  Instagram,
  Twitter,
  Youtube,
  MessageCircle,
  TrendingUp,
  Layout
} from 'lucide-react';

// --- Components ---

const Navbar = () => {
  const [isScrolled, setIsScrolled] = useState(false);
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);

  useEffect(() => {
    const handleScroll = () => setIsScrolled(window.scrollY > 20);
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  return (
    <nav className={`fixed top-0 left-0 right-0 z-50 transition-all duration-300 ${isScrolled ? 'py-4 bg-cosmic-dark/80 backdrop-blur-lg border-b border-cosmic-border' : 'py-6 bg-transparent'}`}>
      <div className="container mx-auto px-6 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="w-10 h-10 bg-accent rounded-xl flex items-center justify-center shadow-[0_0_20px_rgba(0,224,255,0.4)]">
            <TrendingUp className="text-cosmic-dark w-6 h-6" />
          </div>
          <span className="font-display font-bold text-2xl tracking-tight">SMM <span className="text-accent">Bot</span></span>
        </div>

        {/* Desktop Menu */}
        <div className="hidden md:flex items-center gap-8">
          {['Xizmatlar', 'Narxlar', 'Qo\'llanma', 'Yordam'].map((item) => (
            <a key={item} href={`#${item.toLowerCase()}`} className="text-sm font-semibold text-white/70 hover:text-accent transition-colors">{item}</a>
          ))}
          <a href="https://t.me/SMM_Bot" target="_blank" className="btn-primary flex items-center gap-2">
            <Send size={18} />
            Botni ochish
          </a>
        </div>

        {/* Mobile Toggle */}
        <button className="md:hidden text-white" onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)}>
          {isMobileMenuOpen ? <X size={28} /> : <Menu size={28} />}
        </button>
      </div>

      {/* Mobile Menu */}
      <AnimatePresence>
        {isMobileMenuOpen && (
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -20 }}
            className="md:hidden absolute top-full left-0 right-0 bg-cosmic-card border-b border-cosmic-border p-6 flex flex-col gap-4 shadow-2xl"
          >
            {['Xizmatlar', 'Narxlar', 'Qo\'llanma', 'Yordam'].map((item) => (
              <a key={item} href={`#${item.toLowerCase()}`} onClick={() => setIsMobileMenuOpen(false)} className="text-lg font-bold text-white/80 hover:text-accent">{item}</a>
            ))}
            <a href="https://t.me/SMM_Bot" target="_blank" className="btn-primary flex items-center justify-center gap-2 mt-2">
              <Send size={18} />
              Botga o'tish
            </a>
          </motion.div>
        )}
      </AnimatePresence>
    </nav>
  );
};

const Hero = () => {
  return (
    <section className="relative pt-32 pb-20 overflow-hidden">
      {/* Animated Blobs */}
      <div className="absolute top-0 right-0 -translate-y-1/2 translate-x-1/4 w-[500px] h-[500px] bg-accent/20 rounded-full blur-[120px] animate-pulse-glow" />
      <div className="absolute bottom-0 left-0 translate-y-1/2 -translate-x-1/4 w-[400px] h-[400px] bg-gold/10 rounded-full blur-[100px]" />

      <div className="container mx-auto px-6 relative z-10 text-center md:text-left grid md:grid-cols-2 gap-12 items-center">
        <motion.div
          initial={{ opacity: 0, x: -50 }}
          whileInView={{ opacity: 1, x: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.8 }}
        >
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-white/5 border border-white/10 text-accent text-xs font-bold tracking-widest uppercase mb-6 backdrop-blur-sm">
            <Zap size={14} className="fill-accent" />
            Eng mukammal SMM yordamchi
          </div>
          <h1 className="text-5xl md:text-7xl font-display font-bold leading-tight mb-6">
            Ijtimoiy tarmoqlar olamidagi <span className="bg-gradient-to-r from-accent to-blue-500 bg-clip-text text-transparent">Daho.</span>
          </h1>
          <p className="text-lg text-white/60 mb-10 max-w-xl">
            SMM Bot orqali barcha ijtimoiy tarmoqlar uchun avtomatik va tezkor xizmatlardan foydalaning. Obunachilar, layklar, ko'rishlar va o'yin servislarining eng sifatli markazi.
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center md:justify-start">
            <a href="#xizmatlar" className="btn-primary flex items-center justify-center gap-2">
              Xizmatlarni ko'rish
              <ChevronRight size={20} />
            </a>
            <a href="https://t.me/ibrohmwv" target="_blank" className="btn-secondary flex items-center justify-center gap-2">
              <MessageCircle size={20} />
              Adminga yozish
            </a>
          </div>
        </motion.div>

        <motion.div
          className="relative hidden md:block"
          initial={{ opacity: 0, scale: 0.8 }}
          whileInView={{ opacity: 1, scale: 1 }}
          viewport={{ once: true }}
          transition={{ duration: 1 }}
        >
          <div className="relative glass-card p-4 aspect-square max-w-md mx-auto flex items-center justify-center group overflow-hidden">
            <div className="absolute inset-0 bg-gradient-to-tr from-accent/20 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
            <motion.div
              animate={{ y: [0, -20, 0] }}
              transition={{ repeat: Infinity, duration: 6, ease: "easeInOut" }}
            >
              <div className="w-56 h-56 bg-accent/10 rounded-full border border-accent/20 flex items-center justify-center backdrop-blur-2xl shadow-[0_0_50px_rgba(0,224,255,0.2)]">
                <TrendingUp size={100} className="text-accent" />
              </div>
            </motion.div>

            {/* Floating elements */}
            <motion.div
              animate={{ y: [0, 40, 0], x: [0, 20, 0] }}
              transition={{ repeat: Infinity, duration: 8, ease: "easeInOut" }}
              className="absolute top-10 right-10 p-4 glass-card bg-white/5 border-accent/20"
            >
              <Instagram className="text-pink-500" />
            </motion.div>
            <motion.div
              animate={{ y: [0, -30, 0], x: [0, -40, 0] }}
              transition={{ repeat: Infinity, duration: 7, ease: "easeInOut" }}
              className="absolute bottom-10 left-10 p-4 glass-card bg-white/5 border-accent/20"
            >
              <Gamepad2 className="text-gold" />
            </motion.div>
          </div>
        </motion.div>
      </div>
    </section>
  );
};

interface ServiceCardProps {
  icon: React.ElementType;
  title: string;
  desc: string;
  delay: number;
}

const ServiceCard: React.FC<ServiceCardProps> = ({ icon: Icon, title, desc, delay }) => (
  <motion.div
    initial={{ opacity: 0, y: 30 }}
    whileInView={{ opacity: 1, y: 0 }}
    viewport={{ once: true }}
    transition={{ delay, duration: 0.5 }}
    className="glass-card p-8 group relative overflow-hidden"
  >
    <div className="absolute top-0 right-0 -translate-y-1/2 translate-x-1/2 w-24 h-24 bg-accent/5 rounded-full group-hover:bg-accent/10 transition-colors" />
    <div className="w-14 h-14 bg-white/5 rounded-2xl flex items-center justify-center mb-6 border border-white/10 group-hover:border-accent/30 group-hover:bg-accent/5 transition-all">
      <Icon className="text-accent w-7 h-7" />
    </div>
    <h3 className="text-xl font-bold mb-3 font-display">{title}</h3>
    <p className="text-white/50 text-sm leading-relaxed">{desc}</p>
  </motion.div>
);

const Services = () => {
  const data = [
    { icon: Instagram, title: 'Instagram SMM', desc: 'Sifatli obunachilar, layklar va ko\'rishlar. Barchasi avtomatik va tezkor.' },
    { icon: Send, title: 'Telegram Boost', desc: 'Kanal va guruhlar uchun jonli a\'zolar, premium obunachilar va reaksiyalar.' },
    { icon: Youtube, title: 'YouTube Rivoj', desc: 'Kanalni monetizatsiya qilish uchun ko\'rishlar va obunachilar yig\'ish xizmatlari.' },
    { icon: Gamepad2, title: 'O\'yin Servislar', desc: 'PUBG UC, MLBB Olmoslari va boshqa mashhur o\'yinlar uchun hamyonbop servislar.' },
    { icon: Star, title: 'TG Premium & Stars', desc: 'Telegram Premium obunalari va Stars barcha turlari kafolatlangan holda.' },
    { icon: Shield, title: 'Xavfsiz To\'lov', desc: 'CryptoBot yoki UzCard orqali 100% xavfsiz va shaffof to\'lov tizimi.' }
  ];

  return (
    <section id="xizmatlar" className="py-24 container mx-auto px-6">
      <div className="text-center mb-16">
        <h2 className="text-4xl md:text-5xl font-display font-bold mb-4">Mukammal <span className="text-accent">Xizmatlar</span></h2>
        <p className="text-white/50 max-w-2xl mx-auto">Biz faqat eng ishonchli API provayderlar bilan ishlaymiz. Har bir buyurtma tizim tomonidan nazorat qilinadi.</p>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {data.map((item, i) => <ServiceCard key={i} {...item} delay={i * 0.1} />)}
      </div>
    </section>
  );
};

const Footer = () => (
  <footer className="border-t border-cosmic-border pt-20 pb-10">
    <div className="container mx-auto px-6">
      <div className="flex flex-col md:flex-row justify-between items-center gap-10 mb-20 text-center md:text-left">
        <div>
          <div className="flex items-center gap-2 mb-4 justify-center md:justify-start">
            <TrendingUp className="text-accent w-6 h-6" />
            <span className="font-display font-bold text-2xl tracking-tight">SMM Bot</span>
          </div>
          <p className="text-white/40 max-w-sm">Ijtimoiy tarmoqlar va o'yin servislarining eng yuqori sifatli va avtomatlashtirilgan markazi.</p>
        </div>
        <div className="flex gap-4">
          {[Instagram, Twitter, Send, Youtube].map((Icon, i) => (
            <a key={i} href="#" className="w-12 h-12 glass-card flex items-center justify-center hover:scale-110 transition-transform">
              <Icon size={20} className="text-white/60 hover:text-white transition-colors" />
            </a>
          ))}
        </div>
      </div>
      <div className="border-t border-cosmic-border pt-8 text-center text-sm text-white/30">
        © 2026 SMM Bot. Barcha huquqlar himoyalangan. <span className="mx-2">|</span> Markaziy bog'lanish: <a href="https://t.me/ibrohmwv" className="text-accent hover:underline">@ibrohmwv</a>
      </div>
    </div>
  </footer>
);

function App() {
  return (
    <div className="min-h-screen">
      <Navbar />
      <Hero />
      <Services />

      {/* CTA Section */}
      <section className="py-24 container mx-auto px-6">
        <div className="glass-card bg-gradient-to-br from-accent/20 to-blue-500/10 p-12 text-center relative overflow-hidden">
          <div className="absolute top-0 left-0 w-64 h-64 bg-accent/20 rounded-full blur-[100px] -translate-x-1/2 -translate-y-1/2" />
          <div className="relative z-10">
            <h2 className="text-4xl font-display font-bold mb-6">Tayyormisiz? Biz bilan rivojlaning!</h2>
            <p className="text-lg text-white/60 mb-10 max-w-xl mx-auto">Minglab foydalanuvchilar tanlovi. Bir tugma orqali o'z sahifangizni daho darajasiga ko'taring.</p>
            <a href="https://t.me/SMM_Bot" target="_blank" className="btn-primary inline-flex items-center gap-2 transform hover:scale-110">
              <Send size={24} />
              Botni ishga tushirish
            </a>
          </div>
        </div>
      </section>

      <Footer />
    </div>
  );
}

export default App;
