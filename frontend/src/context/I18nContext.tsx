import React, { createContext, useContext, useState, useCallback, useEffect } from 'react'

export type Lang = 'en' | 'te' | 'hi'

const DICT: Record<Lang, Record<string, string>> = {
  en: {
    'nav.home': 'Home',
    'nav.explore': 'Explore Animals',
    'nav.birds': 'Birds',
    'nav.categories': 'Categories',
    'nav.howItWorks': 'How It Works',
    'nav.about': 'About',
    'nav.contact': 'Contact',
    'nav.login': 'Login',
    'nav.register': 'Register',
    'nav.sellAnimal': 'Sell an Animal',
    'hero.tagline': 'Connecting Farmers. Empowering Rural Trade.',
    'hero.title': 'Buy and Sell Farm Animals with Confidence.',
    'hero.subtitle': 'Discover dairy animals, livestock, poultry and birds directly from farmers and trusted sellers across India.',
    'hero.exploreBtn': 'Explore Animals',
    'hero.sellBtn': 'Start Selling',
    'hero.searchPlaceholder': 'Search breed, animal, or location (e.g. Gir, Murrah, Tenali)...',
    'common.viewDetails': 'View Details',
    'common.save': 'Save',
    'common.cancel': 'Cancel',
    'common.logout': 'Logout',
    'common.loading': 'Loading...',
    'common.noResults': 'No results found',
    'common.devMode': 'DEVELOPMENT / TEST PAYMENT MODE',
    'commission.label': 'FarmConnect Commission (10%)',
    'commission.sellerShare': 'Estimated Seller Share (90%)',
  },
  te: {
    'nav.home': 'హోమ్',
    'nav.explore': 'జంతువులను చూడండి',
    'nav.birds': 'పక్షులు',
    'nav.categories': 'వర్గాలు',
    'nav.howItWorks': 'ఇది ఎలా పని చేస్తుంది',
    'nav.about': 'మా గురించి',
    'nav.contact': 'సంప్రదించండి',
    'nav.login': 'లాగిన్',
    'nav.register': 'నమోదు',
    'nav.sellAnimal': 'జంతువును అమ్మండి',
    'hero.tagline': 'రైతులను కలుపుతూ. గ్రామీణ వాణిజ్యాన్ని బలోపేతం చేస్తూ.',
    'hero.title': 'నమ్మకంతో పశువులను కొనండి మరియు అమ్మండి.',
    'hero.subtitle': 'భారతదేశం అంతటా రైతులు మరియు విశ్వసనీయ విక్రేతల నుండి నేరుగా పాడి పశువులు, మేకలు, గొర్రెలు మరియు కోళ్లను కనుగొనండి.',
    'hero.exploreBtn': 'జంతువులను చూడండి',
    'hero.sellBtn': 'అమ్మకం ప్రారంభించండి',
    'common.viewDetails': 'వివరాలు చూడండి',
    'common.logout': 'లాగౌట్',
  },
  hi: {
    'nav.home': 'होम',
    'nav.explore': 'पशु खोजें',
    'nav.birds': 'पक्षी',
    'nav.categories': 'श्रेणियाँ',
    'nav.howItWorks': 'यह कैसे काम करता है',
    'nav.about': 'हमारे बारे में',
    'nav.contact': 'संपर्क करें',
    'nav.login': 'लॉगिन',
    'nav.register': 'पंजीकरण',
    'nav.sellAnimal': 'पशु बेचें',
    'hero.tagline': 'किसानों को जोड़ना। ग्रामीण व्यापार को सशक्त बनाना।',
    'hero.title': 'विश्वास के साथ फार्म पशु खरीदें और बेचें।',
    'hero.subtitle': 'भारत भर के किसानों और विश्वसनीय विक्रेताओं से सीधे दुधारू पशु, बकरी, भेड़, मुर्गी और पक्षी खोजें।',
    'hero.exploreBtn': 'पशु खोजें',
    'hero.sellBtn': 'बेचना शुरू करें',
    'common.viewDetails': 'विवरण देखें',
    'common.logout': 'लॉग आउट',
  },
}

interface I18nCtx {
  lang: Lang
  setLang: (l: Lang) => void
  t: (key: string, fallback?: string) => string
}

const I18nContext = createContext<I18nCtx>({
  lang: 'en',
  setLang: () => {},
  t: (k, f) => f || k,
})

export const I18nProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [lang, setLangState] = useState<Lang>(() => {
    const saved = localStorage.getItem('fc_lang') as Lang | null
    return saved && (saved === 'en' || saved === 'te' || saved === 'hi') ? saved : 'en'
  })

  const setLang = useCallback((l: Lang) => {
    setLangState(l)
    localStorage.setItem('fc_lang', l)
    document.documentElement.lang = l
  }, [])

  useEffect(() => {
    document.documentElement.lang = lang
  }, [lang])

  const t = useCallback(
    (key: string, fallback?: string) => {
      return DICT[lang][key] || DICT.en[key] || fallback || key
    },
    [lang]
  )

  return <I18nContext.Provider value={{ lang, setLang, t }}>{children}</I18nContext.Provider>
}

export const useI18n = () => useContext(I18nContext)
