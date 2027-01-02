(function(){
  var root = document.querySelector('[data-county-map]');
  if(!root) return;
  root.hidden = false;

  var panel = root.querySelector('[data-map-panel]');
  var toggle = root.querySelector('[data-map-toggle]');
  var mapEl = root.querySelector('[data-map-canvas]');
  var zipForm = root.querySelector('[data-zip-form]');
  var zipInput = root.querySelector('[data-zip-input]');
  var locateBtn = root.querySelector('[data-use-location]');
  var sortBtn = root.querySelector('[data-sort-distance]');
  var statusEl = root.querySelector('[data-distance-status]');
  var pinCount = root.querySelector('[data-pin-count]');
  var ZIP_KEY = 'fhd-zip-v1';
  var home = null;
  var sorted = false;
  var map = null;
  var cluster = null;
  var markers = {};
  var zips = null;
  var originalOrder = [];

  var cards = Array.prototype.slice.call(document.querySelectorAll('#providers .listing, #coops .listing'));
  var lists = [];
  cards.forEach(function(card){
    if(lists.indexOf(card.parentNode) === -1) lists.push(card.parentNode);
  });
  lists.forEach(function(list){
    originalOrder.push(Array.prototype.slice.call(list.querySelectorAll(":scope > .listing")));
  });

  function mobile(){ return window.matchMedia('(max-width: 720px)').matches; }

  function setOpen(open){
    panel.hidden = !open;
    toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    toggle.textContent = open ? 'Hide map' : 'Show map';
    if(open) ensureMap();
  }

  function loadCss(href){
    var l = document.createElement('link');
    l.rel = 'stylesheet';
    l.href = href;
    document.head.appendChild(l);
  }
  function loadScript(src){
    return new Promise(function(resolve, reject){
      var s = document.createElement('script');
      s.src = src;
      s.onload = resolve;
      s.onerror = reject;
      document.head.appendChild(s);
    });
  }

  var loading = null;
  function ensureMap(){
    if(map) { setTimeout(function(){ map.invalidateSize(); syncPins(); }, 30); return; }
    if(loading) return;
    var base = root.getAttribute('data-asset-base') || '/';
    loadCss(base + 'assets/vendor/leaflet/leaflet.css');
    loadCss(base + 'assets/vendor/markercluster/MarkerCluster.css');
    loadCss(base + 'assets/vendor/markercluster/MarkerCluster.Default.css');
    loading = loadScript(base + 'assets/vendor/leaflet/leaflet.js').then(function(){
      return loadScript(base + 'assets/vendor/markercluster/leaflet.markercluster.js');
    }).then(function(){
      L.Icon.Default.imagePath = base + 'assets/vendor/leaflet/images/';
      map = L.map(mapEl, {scrollWheelZoom: false});
      L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
      }).addTo(map);
      cluster = L.markerClusterGroup({showCoverageOnHover: false, maxClusterRadius: 42});
      map.addLayer(cluster);
      cards.forEach(function(card){
        var lat = parseFloat(card.getAttribute('data-lat'));
        var lng = parseFloat(card.getAttribute('data-lng'));
        if(!isFinite(lat) || !isFinite(lng)) return;
        var id = card.id;
        var marker = L.marker([lat, lng]);
        marker.bindPopup(popupHtml(card));
        marker.on('popupopen', function(){
          var link = document.querySelector('.map-popup-link[data-target="' + id + '"]');
          if(!link) return;
          link.addEventListener('click', function(ev){
            ev.preventDefault();
            jumpToCard(card);
          });
        });
        markers[id] = marker;
      });
      map.setView([27.95, -82.35], 10);
      syncPins(true);
    }).catch(function(){
      if(statusEl) statusEl.textContent = 'The map could not be loaded. The listings below still work.';
    });
  }

  function esc(s){
    return String(s || '').replace(/[&<>"']/g, function(c){
      return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];
    });
  }
  function popupHtml(card){
    var name = card.querySelector('h3') ? card.querySelector('h3').textContent : '';
    var town = card.getAttribute('data-town') || '';
    var cat = card.getAttribute('data-category') || '';
    return '<div class="map-popup"><strong>' + esc(name) + '</strong>'
      + (town ? '<div>' + esc(town) + '</div>' : '')
      + (cat ? '<div>' + esc(cat) + '</div>' : '')
      + '<a class="map-popup-link" href="#' + esc(card.id) + '" data-target="' + esc(card.id) + '">View listing</a></div>';
  }

  function jumpToCard(card){
    card.classList.remove('is-deferred');
    var details = card.querySelector('details.listing-more');
    if(details) details.open = true;
    card.scrollIntoView({behavior: 'smooth', block: 'center'});
    card.classList.add('is-map-target');
    setTimeout(function(){ card.classList.remove('is-map-target'); }, 2200);
    if(card.id) history.replaceState(null, '', '#' + card.id);
  }

  function pinVisible(card){
    return !card.hidden;
  }

  function syncPins(fit){
    if(!cluster) return;
    cluster.clearLayers();
    var shown = [];
    cards.forEach(function(card){
      var marker = markers[card.id];
      if(!marker || !pinVisible(card)) return;
      cluster.addLayer(marker);
      shown.push(marker);
    });
    if(pinCount) pinCount.textContent = shown.length + (shown.length === 1 ? ' pin' : ' pins');
    if(fit && shown.length){
      var group = L.featureGroup(shown);
      map.fitBounds(group.getBounds().pad(0.18), {maxZoom: 12});
    }
  }

  function haversine(a, b){
    var R = 3958.7613;
    var toRad = Math.PI / 180;
    var dLat = (b[0] - a[0]) * toRad;
    var dLng = (b[1] - a[1]) * toRad;
    var lat1 = a[0] * toRad;
    var lat2 = b[0] * toRad;
    var h = Math.sin(dLat/2)*Math.sin(dLat/2) + Math.cos(lat1)*Math.cos(lat2)*Math.sin(dLng/2)*Math.sin(dLng/2);
    return 2 * R * Math.asin(Math.min(1, Math.sqrt(h)));
  }

  function formatMiles(mi){
    if(mi < 10) return mi.toFixed(1) + ' mi';
    return Math.round(mi) + ' mi';
  }

  function labelDistances(){
    cards.forEach(function(card){
      var el = card.querySelector('[data-distance]');
      if(!el) return;
      if(!home){ el.hidden = true; el.textContent = ''; return; }
      var lat = parseFloat(card.getAttribute('data-lat'));
      var lng = parseFloat(card.getAttribute('data-lng'));
      el.hidden = false;
      if(!isFinite(lat) || !isFinite(lng)){
        el.textContent = 'Distance unknown';
        el.classList.add('is-unknown');
        card.removeAttribute('data-miles');
      } else {
        var mi = haversine(home, [lat, lng]);
        card.setAttribute('data-miles', String(mi));
        el.textContent = formatMiles(mi);
        el.classList.remove('is-unknown');
      }
    });
    if(sortBtn) sortBtn.hidden = !home;
  }

  function applySort(){
    lists.forEach(function(list){
      var items = originalOrder[lists.indexOf(list)].slice();
      items = items.filter(function(node){
        return node.nodeType === 1 && node.classList.contains('listing');
      });
      if(sorted && home){
        items.sort(function(a, b){
          var am = a.hasAttribute('data-miles') ? parseFloat(a.getAttribute('data-miles')) : Infinity;
          var bm = b.hasAttribute('data-miles') ? parseFloat(b.getAttribute('data-miles')) : Infinity;
          if(am === bm){ var ord = originalOrder[lists.indexOf(list)]; return ord.indexOf(a) - ord.indexOf(b); }
          return am - bm;
        });
      }
      items.forEach(function(node){ list.appendChild(node); });
    });
    if(sortBtn){
      sortBtn.setAttribute('aria-pressed', sorted && home ? 'true' : 'false');
      sortBtn.textContent = sorted && home ? 'Sorted by distance' : 'Sort by distance';
    }
  }

  function rememberZip(zip){
    try { localStorage.setItem(ZIP_KEY, zip); } catch(e) {}
  }

  function loadZips(){
    if(zips) return Promise.resolve(zips);
    var base = root.getAttribute('data-asset-base') || '/';
    return fetch(base + 'assets/fl-zip-centroids.json').then(function(r){ return r.json(); }).then(function(data){
      zips = data;
      return zips;
    });
  }

  function useZip(zip, save){
    zip = String(zip || '').trim();
    if(!/^\d{5}$/.test(zip)){
      statusEl.textContent = 'Enter a 5-digit Florida ZIP code.';
      return;
    }
    loadZips().then(function(data){
      if(!data[zip]){
        statusEl.textContent = 'That ZIP code is not in the Florida ZIP list.';
        return;
      }
      home = data[zip];
      if(save) rememberZip(zip);
      statusEl.textContent = 'Distances are approximate straight-line miles from ZIP ' + zip + '.';
      labelDistances();
      if(sorted) applySort();
    }).catch(function(){
      statusEl.textContent = 'ZIP lookup is unavailable right now.';
    });
  }

  zipForm.addEventListener('submit', function(ev){
    ev.preventDefault();
    useZip(zipInput.value, true);
  });

  locateBtn.addEventListener('click', function(){
    if(!navigator.geolocation){
      statusEl.textContent = 'This browser cannot share a location.';
      return;
    }
    statusEl.textContent = 'Finding your location…';
    navigator.geolocation.getCurrentPosition(function(pos){
      home = [pos.coords.latitude, pos.coords.longitude];
      statusEl.textContent = 'Distances are approximate straight-line miles from your location.';
      labelDistances();
      if(sorted) applySort();
    }, function(){
      statusEl.textContent = 'Location was not shared. You can enter a ZIP code instead.';
    }, {enableHighAccuracy: false, timeout: 10000, maximumAge: 60000});
  });

  sortBtn.addEventListener('click', function(){
    if(!home) return;
    sorted = !sorted;
    applySort();
  });

  toggle.addEventListener('click', function(){
    setOpen(panel.hidden);
  });

  var observer = new MutationObserver(function(){ syncPins(false); });
  cards.forEach(function(card){
    observer.observe(card, {attributes: true, attributeFilter: ['hidden', 'class']});
  });

  setOpen(!mobile());

  try {
    var savedZip = localStorage.getItem(ZIP_KEY);
    if(savedZip && /^\d{5}$/.test(savedZip)){
      zipInput.value = savedZip;
      useZip(savedZip, false);
    }
  } catch(e) {}
})();
