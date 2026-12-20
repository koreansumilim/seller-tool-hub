/* ==========================================================================
   SellerStack Lab — app.js
   Reads window.SELLERSTACK_CONFIG (config.js) and wires:
   - affiliate CTA links (6 tools) + sponsored rel when tracked:true
   - the ListingPull Pro promo card
   - the 2-question "Find My Stack" picker
   ========================================================================== */
(function () {
  'use strict';

  var CFG = window.SELLERSTACK_CONFIG || {};

  var Q1_LABELS = {
    'etsy-pod': 'Etsy POD',
    'digital': 'Digital products',
    'creator': 'Newsletter & creator',
    'shopify': 'Shopify store'
  };

  var Q2_LABELS = {
    design: 'Design & branding',
    fulfill: 'Sourcing & fulfillment',
    research: 'Research & SEO',
    store: 'Store & checkout',
    audience: 'Email & audience'
  };

  /* tool id -> (q1 -> q2 -> ordered list of 3 tool ids) */
  var STACK_MAP = {
    'etsy-pod': {
      design: ['kittl', 'printify', 'everbee'],
      fulfill: ['printify', 'printful', 'kittl'],
      research: ['everbee', 'kittl', 'printify'],
      store: ['shopify', 'printify', 'kittl'],
      audience: ['beehiiv', 'kittl', 'everbee']
    },
    'digital': {
      design: ['kittl', 'shopify', 'beehiiv'],
      fulfill: ['shopify', 'kittl', 'beehiiv'],
      research: ['everbee', 'kittl', 'shopify'],
      store: ['shopify', 'kittl', 'beehiiv'],
      audience: ['beehiiv', 'kittl', 'shopify']
    },
    'creator': {
      design: ['kittl', 'beehiiv', 'shopify'],
      fulfill: ['beehiiv', 'shopify', 'kittl'],
      research: ['everbee', 'beehiiv', 'kittl'],
      store: ['shopify', 'beehiiv', 'kittl'],
      audience: ['beehiiv', 'kittl', 'shopify']
    },
    'shopify': {
      design: ['kittl', 'printful', 'printify'],
      fulfill: ['printful', 'printify', 'kittl'],
      research: ['everbee', 'kittl', 'printful'],
      store: ['shopify', 'printful', 'printify'],
      audience: ['beehiiv', 'shopify', 'kittl']
    }
  };

  var TOOL_META = {
    kittl: {
      name: 'Kittl',
      price: 'from $19/mo · $14/mo billed yearly',
      bestFor: 'AI design, vectors & mockups for POD and digital products'
    },
    shopify: {
      name: 'Shopify',
      price: 'from $39/mo · $29/mo billed yearly',
      bestFor: 'Your own branded store, checkout and app stack'
    },
    printify: {
      name: 'Printify',
      price: 'Free plan · Premium $39/mo ($24.99 yearly)',
      bestFor: 'The largest POD catalog and lowest base cost from 70+ providers'
    },
    printful: {
      name: 'Printful',
      price: 'Free plan · Growth $24.99/mo',
      bestFor: 'In-house print-on-demand with a 3-step quality check'
    },
    everbee: {
      name: 'EverBee',
      price: 'Free Hobby · Growth $39/mo ($24.99 yearly)',
      bestFor: 'Etsy product research, keywords and tags'
    },
    beehiiv: {
      name: 'beehiiv',
      price: 'Free to 2,500 subs · Lite $59/mo ($49 yearly)',
      bestFor: 'Newsletter growth and 0% take-rate monetisation'
    }
  };

  var BADGES = ['Best match', 'Strong second', 'Nice add-on'];

  var state = { q1: null, q2: null };

  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function linkFor(id) {
    var l = (CFG.affiliateLinks || {})[id] || {};
    return { url: l.url || '#', tracked: !!l.tracked, name: l.name || (TOOL_META[id] ? TOOL_META[id].name : id) };
  }

  /* ------------------------------------------------------------------ */
  /* 1. Affiliate links                                                  */
  /* ------------------------------------------------------------------ */
  function applyAffiliateLinks() {
    var nodes = document.querySelectorAll('a[data-aff]');
    Array.prototype.forEach.call(nodes, function (a) {
      var id = a.getAttribute('data-aff');
      var l = linkFor(id);
      a.setAttribute('href', l.url);
      a.setAttribute('target', '_blank');
      a.setAttribute('rel', l.tracked ? 'sponsored noopener' : 'noopener');
      a.setAttribute('data-tracked', l.tracked ? 'true' : 'false');
    });
  }

  /* ------------------------------------------------------------------ */
  /* 2. ListingPull Pro promo card                                       */
  /* ------------------------------------------------------------------ */
  function applyListingPull() {
    var el = document.getElementById('listingpull-banner');
    if (!el) return;
    var lp = CFG.listingPull || {};
    if (lp.enabled === false) {
      el.hidden = true;
      el.setAttribute('data-state', 'off');
      return;
    }
    el.hidden = false;
    el.setAttribute('data-state', 'active');

    var set = function (id, text) {
      var n = document.getElementById(id);
      if (n && text != null) n.textContent = text;
    };
    set('listingpull-badge', lp.badge);
    set('listingpull-title', lp.title);
    set('listingpull-desc', lp.description);
    set('listingpull-note', lp.note);
    set('listingpull-price', lp.priceLabel);
    var priceEl = el.querySelector('.lp-price');
    if (priceEl && lp.priceNote) {
      priceEl.innerHTML = '<strong id="listingpull-price">' + esc(lp.priceLabel) + '</strong> ' + esc(lp.priceNote);
    }
    var chips = document.getElementById('listingpull-chips');
    if (chips && lp.chips && lp.chips.length) {
      chips.innerHTML = lp.chips.map(function (c) { return '<li>' + esc(c) + '</li>'; }).join('');
    }
    var cta = document.getElementById('listingpull-cta');
    if (cta) {
      if (lp.url) cta.setAttribute('href', lp.url);
      if (lp.ctaLabel) cta.innerHTML = esc(lp.ctaLabel) + ' <span aria-hidden="true">↗</span>';
    }
  }

  /* ------------------------------------------------------------------ */
  /* 3. Cross-links                                                      */
  /* ------------------------------------------------------------------ */
  function applyCrossLinks() {
    var cross = CFG.crossLinks || {};
    var nodes = document.querySelectorAll('[data-cross]');
    Array.prototype.forEach.call(nodes, function (a) {
      var c = cross[a.getAttribute('data-cross')];
      if (c && c.url) a.setAttribute('href', c.url);
    });
  }

  /* ------------------------------------------------------------------ */
  /* 4. Find My Stack                                                    */
  /* ------------------------------------------------------------------ */
  function setQ2Enabled(enabled) {
    var q2 = document.getElementById('q2-block');
    if (!q2) return;
    if (enabled) q2.removeAttribute('disabled');
    else q2.setAttribute('disabled', '');
  }

  function syncPressed() {
    var btns = document.querySelectorAll('#quiz .opt');
    Array.prototype.forEach.call(btns, function (b) {
      var q = b.getAttribute('data-q');
      var v = b.getAttribute('data-value');
      var on = (q === '1' && state.q1 === v) || (q === '2' && state.q2 === v);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
      if (on) b.classList.add('is-on'); else b.classList.remove('is-on');
    });
  }

  function renderFinder() {
    var box = document.getElementById('finder-result');
    if (!box) return;
    if (!state.q1 || !state.q2) {
      box.hidden = true;
      box.innerHTML = '';
      return;
    }
    var list = (STACK_MAP[state.q1] || {})[state.q2];
    if (!list) { box.hidden = true; return; }
    var q1Label = Q1_LABELS[state.q1];
    var q2Label = Q2_LABELS[state.q2];
    var names = list.map(function (id) { return TOOL_META[id].name; });
    var summary = 'Start with <strong>' + esc(names[0]) + '</strong>, then add ' + esc(names[1]) + ' and ' + esc(names[2]) + ' as you grow.';

    var items = list.map(function (id, i) {
      var meta = TOOL_META[id];
      var l = linkFor(id);
      var rel = l.tracked ? 'sponsored noopener' : 'noopener';
      return '' +
        '<li class="stack-item' + (i === 0 ? ' is-top' : '') + '" data-stack-tool="' + esc(id) + '">' +
          '<span class="stack-rank" aria-hidden="true">' + (i + 1) + '</span>' +
          '<div class="stack-main">' +
            '<p class="stack-badge' + (i === 0 ? ' badge-top' : '') + '">' + esc(BADGES[i]) + '</p>' +
            '<h4>' + esc(meta.name) + ' <span class="stack-price">' + esc(meta.price) + '</span></h4>' +
            '<p class="stack-fit">' + esc(meta.bestFor) + '</p>' +
          '</div>' +
          '<div class="stack-actions">' +
            '<a class="btn btn-sm btn-aff" data-aff="' + esc(id) + '" data-tracked="' + (l.tracked ? 'true' : 'false') + '" href="' + esc(l.url) + '" target="_blank" rel="' + rel + '">Visit ' + esc(meta.name) + ' <span aria-hidden="true">↗</span></a>' +
            '<a class="stack-review" href="#review-' + esc(id) + '">Read review</a>' +
          '</div>' +
        '</li>';
    }).join('');

    box.innerHTML = '' +
      '<div class="result-head">' +
        '<p class="eyebrow">Your recommended stack</p>' +
        '<h3 id="finder-result-title">' + esc(q1Label) + ' · ' + esc(q2Label) + ' first</h3>' +
        '<p class="result-sum">' + summary + '</p>' +
      '</div>' +
      '<ol class="stack-list">' + items + '</ol>' +
      '<div class="result-foot">' +
        '<a class="result-all" href="#compare">Compare all 6 tools ↓</a>' +
        '<button type="button" class="link-btn" id="finder-reset">Start over</button>' +
      '</div>';
    box.hidden = false;

    var reset = document.getElementById('finder-reset');
    if (reset) reset.addEventListener('click', resetFinder);
  }

  function resetFinder() {
    state.q1 = null;
    state.q2 = null;
    setQ2Enabled(false);
    syncPressed();
    renderFinder();
    var q1 = document.getElementById('q1-block');
    if (q1 && q1.scrollIntoView) q1.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }

  function bindFinder() {
    var btns = document.querySelectorAll('#quiz .opt');
    Array.prototype.forEach.call(btns, function (b) {
      b.addEventListener('click', function () {
        var q = b.getAttribute('data-q');
        var v = b.getAttribute('data-value');
        if (q === '1') {
          state.q1 = v;
          setQ2Enabled(true);
        } else if (q === '2') {
          if (!state.q1) return;
          state.q2 = v;
        }
        syncPressed();
        renderFinder();
        if (q === '2') {
          var box = document.getElementById('finder-result');
          if (box && !box.hidden && box.scrollIntoView) {
            box.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
          }
        }
      });
    });
  }

  function init() {
    applyAffiliateLinks();
    applyListingPull();
    applyCrossLinks();
    bindFinder();
    syncPressed();
    setQ2Enabled(false);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

  window.SellerStack = {
    state: state,
    STACK_MAP: STACK_MAP,
    TOOL_META: TOOL_META,
    Q1_LABELS: Q1_LABELS,
    Q2_LABELS: Q2_LABELS,
    linkFor: linkFor,
    applyAffiliateLinks: applyAffiliateLinks,
    applyListingPull: applyListingPull,
    applyCrossLinks: applyCrossLinks,
    renderFinder: renderFinder,
    resetFinder: resetFinder
  };
})();
