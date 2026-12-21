/* ==========================================================================
   SellerStack Lab — site config (100% static, no build step)
   --------------------------------------------------------------------------
   HOW TO ADD YOUR AFFILIATE TRACKING LINKS (takes 10 seconds):
   1) Sign up for each programme at the `applyUrl` below.
   2) Paste the tracking link you receive into that tool's `url`.
   3) Change that tool's `tracked` from false to true.
   4) Commit + push. The CTA buttons switch to rel="sponsored noopener".
   Until then every CTA points at the tool's official website (rel="noopener").
   ========================================================================== */
window.SELLERSTACK_CONFIG = {
  siteUrl: 'https://koreansumilim.github.io/seller-tool-hub/',
  updated: '2026-12-22',

  /* ---- 6 affiliate link fields ------------------------------------------ */
  affiliateLinks: {
    kittl: {
      name: 'Kittl',
      url: 'https://www.kittl.com/',
      applyUrl: 'https://www.kittl.com/partners/affiliates',
      tracked: false
    },
    shopify: {
      name: 'Shopify',
      url: 'https://www.shopify.com/',
      applyUrl: 'https://www.shopify.com/affiliates',
      tracked: false
    },
    printify: {
      name: 'Printify',
      url: 'https://printify.com/',
      applyUrl: 'https://printify.com/affiliate/',
      tracked: false
    },
    printful: {
      name: 'Printful',
      url: 'https://www.printful.com/',
      applyUrl: 'https://www.printful.com/affiliates',
      tracked: false
    },
    everbee: {
      name: 'EverBee',
      /* Friends of EverBee (Rewardful) — 30% recurring, 12 months. Personal link. */
      url: 'https://www.everbee.io/?via=sumi',
      applyUrl: 'https://everbee.getrewardful.com/signup',
      tracked: true
    },
    beehiiv: {
      name: 'beehiiv',
      url: 'https://www.beehiiv.com/',
      applyUrl: 'https://www.beehiiv.com/partners',
      tracked: false
    }
  },

  /* ---- ListingPull Pro ($9.99) promo card -------------------------------- */
  listingPull: {
    enabled: true,
    badge: 'Seller research · ListingPull v2.0',
    title: 'Spying on top Etsy competitors before you design your next product?',
    description: 'Extract all 13 hidden SEO tags, product MP4 videos, HD photos & 1–3★ review pain-points to Excel (.xlsx) in 1 click — $9.99 once, no $29/mo subscription.',
    priceLabel: '$9.99',
    priceNote: 'once',
    chips: ['13 hidden SEO tags', 'MP4 videos', 'HD photos', '1–3★ review pain-points', 'Excel (.xlsx)'],
    ctaLabel: 'Get ListingPull Pro ($9.99)',
    url: 'https://standby76.gumroad.com/l/listingpull-pro',
    note: 'One-time payment · Lifetime license · Works on Etsy & Shopify listings · 100% local in your browser'
  },

  /* ---- Cross-links to our other free tools ------------------------------- */
  crossLinks: {
    etsyCalc: {
      label: 'Etsy Fee & Profit Calculator',
      url: 'https://koreansumilim.github.io/etsy-profit-calculator/'
    },
    rootPortal: {
      label: 'All free tools',
      url: 'https://koreansumilim.github.io/'
    }
  }
};
