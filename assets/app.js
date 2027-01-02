(function(){
  // Copy buttons for starter prompts
  document.querySelectorAll('[data-copy]').forEach(function(btn){
    btn.addEventListener('click', function(){
      var el = document.getElementById(btn.getAttribute('data-copy'));
      if(!el) return;
      var text = el.textContent;
      var done = function(){ var t = btn.textContent; btn.textContent = 'Copied'; setTimeout(function(){ btn.textContent = t; }, 1500); };
      if(navigator.clipboard && navigator.clipboard.writeText){ navigator.clipboard.writeText(text).then(done, function(){}); }
      else { var ta = document.createElement('textarea'); ta.value = text; document.body.appendChild(ta); ta.select(); try { document.execCommand('copy'); done(); } catch(err) {} document.body.removeChild(ta); }
    });
  });

  function norm(s){return (s||'').toLowerCase().trim();}
  function tokens(q){return norm(q).split(/\s+/).filter(Boolean);}
  function matches(el,toks){var hay=el.getAttribute('data-search')||'';return toks.every(function(t){return hay.indexOf(t)!==-1;});}

  // County-wide search: filters providers, co-ops, and evaluators on a county page
  var countySearch=document.getElementById('county-search');
  var countyToks=[];
  function countyOk(card){return !countyToks.length||matches(card,countyToks);}
  var refreshers=[];


  // Homepage instant search
  var hs=document.getElementById('home-search');
  if(hs){
    var list=document.getElementById('home-results'), items=list.querySelectorAll('.result'), count=document.getElementById('home-count');
    hs.addEventListener('input',function(){
      var toks=tokens(hs.value), n=0;
      if(!toks.length){list.hidden=true;count.textContent='';return;}
      items.forEach(function(li){var ok=matches(li,toks);li.hidden=!ok;if(ok)n++;});
      list.hidden=false;count.textContent=n? n+' match'+(n===1?'':'es') : 'No matches. Try another word.';
    });
  }

  // Listing pages filter (one or more filter groups per page)
  document.querySelectorAll('[data-filter-root]').forEach(function(root){
    var search=root.querySelector('[data-filter-search]') || root.querySelector('input[type=search]');
    if(!search) return;
    var cat=root.querySelector('[data-filter-category]') || root.querySelector('select');
    var su=root.querySelector('[data-filter-stepup]') || root.querySelector('input[type=checkbox]');
    var tierWrap=root.nextElementSibling && root.nextElementSibling.hasAttribute('data-filter-tier') ? root.nextElementSibling : null;
    var tierBtns=tierWrap ? tierWrap.querySelectorAll('[data-tier]') : [];
    var tier='all';
    var scope=root.closest('[data-listing-scope]') || root.parentElement;
    var cards=scope.querySelectorAll('.listing');
    var cnt=root.querySelector('[data-filter-count]') || root.querySelector('.count');
    var empty=scope.querySelector('[data-filter-empty]') || scope.querySelector('.empty');
    function apply(){
      var toks=tokens(search.value), c=cat?cat.value:'', onlySU=su&&su.checked, n=0;
      cards.forEach(function(card){
        var ok=matches(card,toks)&&countyOk(card)&&(!c||card.getAttribute('data-category')===c)&&(!onlySU||card.getAttribute('data-stepup')==='yes')&&(tier==='all'||card.getAttribute('data-su-tier')===tier);
        card.hidden=!ok; if(ok)n++;
      });
      if(cnt) cnt.textContent='Showing '+n+' of '+cards.length+' listings';
      if(empty){
        empty.hidden=n!==0;
        if(tier==='reimb' && n===0) empty.textContent='No Reimbursement-ready listings here yet. Independent tutors and instructors can ask to be listed: see the For Providers page.';
        else empty.textContent=empty.getAttribute('data-default-empty')||empty.textContent;
      }
    }
    if(empty) empty.setAttribute('data-default-empty', empty.textContent);
    tierBtns.forEach(function(b){b.addEventListener('click',function(){
      tier=b.getAttribute('data-tier');
      tierBtns.forEach(function(x){var on=x===b;x.classList.toggle('is-active',on);x.setAttribute('aria-pressed',on?'true':'false');});
      apply();
    });});
    search.addEventListener('input',apply); if(cat)cat.addEventListener('change',apply); if(su)su.addEventListener('change',apply);
    refreshers.push(apply);
    apply();
  });

  // Evaluators on county pages (no own filter bar): respond to the county-wide search
  document.querySelectorAll('.county-sec#evaluators [data-listing-scope]').forEach(function(scope){
    var cards=scope.querySelectorAll('.listing'), empty=scope.querySelector('[data-county-empty]');
    refreshers.push(function(){
      var n=0;
      cards.forEach(function(card){var ok=countyOk(card);card.hidden=!ok;if(ok)n++;});
      if(empty) empty.hidden=n!==0;
    });
  });

  if(countySearch){
    var ccount=document.querySelector('[data-county-count]');
    var allCards=document.querySelectorAll('.county-sec .listing');
    countySearch.addEventListener('input',function(){
      countyToks=tokens(countySearch.value);
      refreshers.forEach(function(f){f();});
      if(ccount){
        if(!countyToks.length){ccount.textContent='';return;}
        var n=0; allCards.forEach(function(c){if(!c.hidden)n++;});
        ccount.textContent=n? n+' matching listing'+(n===1?'':'s')+' on this page' : 'No listings match. Try another word.';
      }
    });
  }

  // Curriculum table filter
  var cs=document.getElementById('c-search');
  if(cs){
    var subj=document.getElementById('c-subject'), rows=document.querySelectorAll('#curricula-table tbody tr'), cc=document.getElementById('c-count'), ce=document.getElementById('c-empty');
    function applyC(){
      var toks=tokens(cs.value), s=subj.value, n=0;
      rows.forEach(function(r){
        var subs=(r.getAttribute('data-subject')||'').split('|');
        var ok=matches(r,toks)&&(!s||subs.indexOf(s)!==-1);
        r.hidden=!ok; if(ok)n++;
      });
      cc.textContent='Showing '+n+' of '+rows.length+' curricula';
      ce.hidden=n!==0;
    }
    cs.addEventListener('input',applyC); subj.addEventListener('change',applyC); applyC();
  }
  var ftCounty=document.getElementById('ft-county');
  if(ftCounty){
    var ftCat='';
    var ftChipBtns=document.querySelectorAll('[data-ft-category]');
    var ftClear=document.getElementById('ft-clear');
    var ftRegion=document.getElementById('ft-region'), ftSearch=document.getElementById('ft-search'), ftCards=document.querySelectorAll('#ft-list .ft-card'), ftCount=document.getElementById('ft-count'), ftEmpty=document.getElementById('ft-empty');
    try{
      var params=new URLSearchParams(window.location.search);
      var qp=params.get('county');
      if(qp){ftCounty.value=qp;}
      var rp=params.get('region');
      if(rp){ftRegion.value=rp;}
      var sq=params.get('q');
      if(sq){ftSearch.value=sq;}
      var cq=params.get('category');
      if(cq){
        ftCat=cq;
        ftChipBtns.forEach(function(x){
          var on=(x.getAttribute('data-ft-category')||'')===ftCat;
          x.classList.toggle('is-active', on);
          x.setAttribute('aria-pressed', on?'true':'false');
        });
      }
    }catch(err){}
    function applyFT(){
      var c=ftCounty.value, reg=ftRegion.value, toks=tokens(ftSearch.value), n=0;
      ftCards.forEach(function(card){
        var county=card.getAttribute('data-county');
        var ok=(!c||county===c||county==='statewide'&&c==='statewide')
          &&(!reg||card.getAttribute('data-region')===reg)
          &&(!ftCat||card.getAttribute('data-category')===ftCat)
          &&matches(card,toks);
        card.hidden=!ok;
        if(ok)n++;
      });
      ftCount.textContent='Showing '+n+' of '+ftCards.length+' field trip programs';
      ftEmpty.hidden=n!==0;
      if(ftClear) ftClear.hidden=!(c||reg||ftSearch.value.trim()||ftCat);
      setQuery({county:c, region:reg, q:ftSearch.value.trim(), category:ftCat});
    }
    ftChipBtns.forEach(function(btn){
      btn.addEventListener('click', function(){
        ftCat=btn.getAttribute('data-ft-category')||'';
        ftChipBtns.forEach(function(x){
          var on=x===btn;
          x.classList.toggle('is-active', on);
          x.setAttribute('aria-pressed', on?'true':'false');
        });
        applyFT();
      });
    });
    if(ftClear){
      ftClear.addEventListener('click', function(){
        ftCounty.value='';
        ftRegion.value='';
        ftSearch.value='';
        ftCat='';
        ftChipBtns.forEach(function(x){
          var on=(x.getAttribute('data-ft-category')||'')==='';
          x.classList.toggle('is-active', on);
          x.setAttribute('aria-pressed', on?'true':'false');
        });
        applyFT();
      });
    }
    ftCounty.addEventListener('change',applyFT);
    ftRegion.addEventListener('change',applyFT);
    ftSearch.addEventListener('input',applyFT);
    applyFT();
  }

  function setQuery(params){
    try {
      var url = new URL(window.location.href);
      Object.keys(params).forEach(function(k){
        var v = params[k];
        if(v) url.searchParams.set(k, v);
        else url.searchParams.delete(k);
      });
      history.replaceState(null, '', url.pathname + url.search + url.hash);
    } catch (err) {}
  }
  function readParam(name){
    try { return new URLSearchParams(window.location.search).get(name) || ''; }
    catch (err) { return ''; }
  }

  var homeCombo = document.getElementById('home-combo');
  if(hs && homeCombo){
    var homeCounty = document.getElementById('home-county');
    var homeList = document.getElementById('home-results');
    var homeItems = homeList.querySelectorAll('.result');
    var homeCount = document.getElementById('home-count');
    function homeCountyMatch(li){
      var slug = homeCounty ? homeCounty.value : '';
      if(!slug) return true;
      var a = li.querySelector('a');
      var href = a ? a.getAttribute('href') || '' : '';
      return href.indexOf('/counties/' + slug + '/') !== -1;
    }
    function applyHome(){
      var toks = tokens(hs.value), n = 0;
      var slug = homeCounty ? homeCounty.value : '';
      if(!toks.length){
        homeList.hidden = true;
        homeCount.textContent = '';
        setQuery({q:'', county: slug});
        return;
      }
      homeItems.forEach(function(li){
        var ok = matches(li, toks) && homeCountyMatch(li);
        li.hidden = !ok;
        if(ok) n++;
      });
      homeList.hidden = false;
      homeCount.textContent = n ? n + ' match' + (n === 1 ? '' : 'es') : 'No matches. Try another word.';
      setQuery({q: hs.value.trim(), county: slug});
    }
    var initialQ = readParam('q');
    var initialCounty = readParam('county');
    if(initialQ) hs.value = initialQ;
    if(initialCounty && homeCounty){
      for(var i=0;i<homeCounty.options.length;i++){
        if(homeCounty.options[i].value === initialCounty) homeCounty.value = initialCounty;
      }
    }
    hs.addEventListener('input', applyHome);
    if(homeCounty) homeCounty.addEventListener('change', applyHome);
    homeCombo.addEventListener('submit', function(ev){
      ev.preventDefault();
      var slug = homeCounty ? homeCounty.value : '';
      var q = hs.value.trim();
      if(slug){
        window.location.href = '/counties/' + encodeURIComponent(slug) + '/' + (q ? '?q=' + encodeURIComponent(q) : '');
        return;
      }
      applyHome();
    });
    if(initialQ || initialCounty) applyHome();
  }

  var countyTools = document.querySelector('[data-county-tools]');
  if(countyTools && countySearch){
    var group = '';
    var stepChip = false;
    var tier = 'all';
    var cat = '';
    var expanded = false;
    var providerScope = document.querySelector('#providers');
    var providerCards = providerScope ? providerScope.querySelectorAll('.listing') : [];
    var showMore = document.querySelector('[data-show-more]');
    var catSelect = countyTools.querySelector('[data-provider-category]');
    var tierBtns = countyTools.querySelectorAll('[data-tier]');
    var activeBox = countyTools.querySelector('[data-active-filters]');
    var clearBtn = countyTools.querySelector('[data-clear-filters]');
    var groupButtons = countyTools.querySelectorAll('[data-group]');
    var stepButton = countyTools.querySelector('[data-stepup-chip]');
    var groupLabels = {coop:'Co-ops & Hybrid', tutoring:'Tutoring', stem:'STEM', arts:'Arts & Music', sports:'Sports & PE'};

    function providerMatches(card){
      var groups = (card.getAttribute('data-groups') || '').split(/\s+/);
      var okGroup = !group || groups.indexOf(group) !== -1;
      var okStep = !stepChip || card.getAttribute('data-stepup') === 'yes';
      var okTier = tier === 'all' || card.getAttribute('data-su-tier') === tier;
      var okCat = !cat || card.getAttribute('data-category') === cat;
      return okGroup && okStep && okTier && okCat && countyOk(card);
    }
    function filtersActive(){
      return !!(countySearch.value.trim() || group || stepChip || tier !== 'all' || cat);
    }
    function renderActive(){
      if(!activeBox) return;
      var bits = [];
      if(countySearch.value.trim()) bits.push(['q', 'Search: ' + countySearch.value.trim()]);
      if(group) bits.push(['group', groupLabels[group] || group]);
      if(stepChip) bits.push(['stepup', 'Mentions Step Up']);
      if(cat) bits.push(['cat', cat]);
      if(tier === 'direct') bits.push(['tier', 'Step Up Direct Pay / Approved']);
      if(tier === 'reimb') bits.push(['tier', 'Reimbursement-ready']);
      activeBox.innerHTML = '';
      bits.forEach(function(pair){
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'active-chip';
        b.setAttribute('data-remove', pair[0]);
        b.textContent = pair[1] + ' ×';
        activeBox.appendChild(b);
      });
      activeBox.hidden = bits.length === 0;
      if(clearBtn) clearBtn.hidden = bits.length === 0;
    }
    function applyProviders(){
      var n = 0, visible = 0;
      var limit = !expanded && !filtersActive();
      providerCards.forEach(function(card){
        var ok = providerMatches(card);
        card.hidden = !ok;
        card.classList.remove('is-deferred');
        if(ok){
          n++;
          visible++;
          if(limit && visible > 18) card.classList.add('is-deferred');
        }
      });
      if(showMore){
        var deferred = providerScope ? providerScope.querySelectorAll('.listing.is-deferred').length : 0;
        showMore.hidden = deferred === 0;
      }
      var cnt = countyTools.querySelector('[data-county-count]');
      if(cnt) cnt.textContent = 'Showing ' + n + ' of ' + providerCards.length + ' listings';
      renderActive();
      setQuery({
        q: countySearch.value.trim(),
        group: group,
        stepup: stepChip ? '1' : '',
        tier: tier === 'all' ? '' : tier,
        cat: cat
      });
    }
    function refreshCounty(){
      countyToks = tokens(countySearch.value);
      applyProviders();
      refreshers.forEach(function(f){ f(); });
    }
    groupButtons.forEach(function(btn){
      btn.addEventListener('click', function(){
        group = btn.getAttribute('data-group') || '';
        groupButtons.forEach(function(x){
          var on = x === btn;
          x.classList.toggle('is-active', on);
          x.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
        expanded = false;
        refreshCounty();
      });
    });
    if(stepButton){
      stepButton.addEventListener('click', function(){
        stepChip = !stepChip;
        stepButton.classList.toggle('is-active', stepChip);
        stepButton.setAttribute('aria-pressed', stepChip ? 'true' : 'false');
        refreshCounty();
      });
    }
    tierBtns.forEach(function(b){
      b.addEventListener('click', function(){
        tier = b.getAttribute('data-tier') || 'all';
        tierBtns.forEach(function(x){
          var on = x === b;
          x.classList.toggle('is-active', on);
          x.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
        refreshCounty();
      });
    });
    if(catSelect){
      catSelect.addEventListener('change', function(){
        cat = catSelect.value;
        refreshCounty();
      });
    }
    countySearch.addEventListener('input', refreshCounty);
    var countyForm = countyTools.querySelector('[data-county-form]');
    if(countyForm) countyForm.addEventListener('submit', function(ev){ ev.preventDefault(); refreshCounty(); });
    if(showMore){
      showMore.addEventListener('click', function(){
        expanded = true;
        applyProviders();
      });
    }
    if(activeBox){
      activeBox.addEventListener('click', function(ev){
        var btn = ev.target.closest('[data-remove]');
        if(!btn) return;
        var key = btn.getAttribute('data-remove');
        if(key === 'q') countySearch.value = '';
        if(key === 'group'){
          group = '';
          groupButtons.forEach(function(x){
            var on = (x.getAttribute('data-group') || '') === '';
            x.classList.toggle('is-active', on);
            x.setAttribute('aria-pressed', on ? 'true' : 'false');
          });
        }
        if(key === 'stepup'){
          stepChip = false;
          if(stepButton){ stepButton.classList.remove('is-active'); stepButton.setAttribute('aria-pressed','false'); }
        }
        if(key === 'cat'){ cat = ''; if(catSelect) catSelect.value = ''; }
        if(key === 'tier'){
          tier = 'all';
          tierBtns.forEach(function(x){
            var on = x.getAttribute('data-tier') === 'all';
            x.classList.toggle('is-active', on);
            x.setAttribute('aria-pressed', on ? 'true' : 'false');
          });
        }
        refreshCounty();
      });
    }
    if(clearBtn){
      clearBtn.addEventListener('click', function(){
        countySearch.value = '';
        group = '';
        stepChip = false;
        tier = 'all';
        cat = '';
        expanded = false;
        groupButtons.forEach(function(x){
          var on = (x.getAttribute('data-group') || '') === '';
          x.classList.toggle('is-active', on);
          x.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
        if(stepButton){ stepButton.classList.remove('is-active'); stepButton.setAttribute('aria-pressed','false'); }
        if(catSelect) catSelect.value = '';
        tierBtns.forEach(function(x){
          var on = x.getAttribute('data-tier') === 'all';
          x.classList.toggle('is-active', on);
          x.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
        refreshCounty();
      });
    }
    var q0 = readParam('q');
    var g0 = readParam('group');
    var s0 = readParam('stepup');
    var t0 = readParam('tier');
    var c0 = readParam('cat');
    if(q0) countySearch.value = q0;
    if(g0 && groupLabels[g0]){
      group = g0;
      groupButtons.forEach(function(x){
        var on = (x.getAttribute('data-group') || '') === group;
        x.classList.toggle('is-active', on);
        x.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
    }
    if(s0 === '1'){
      stepChip = true;
      if(stepButton){ stepButton.classList.add('is-active'); stepButton.setAttribute('aria-pressed','true'); }
    }
    if(t0 === 'direct' || t0 === 'reimb'){
      tier = t0;
      tierBtns.forEach(function(x){
        var on = x.getAttribute('data-tier') === tier;
        x.classList.toggle('is-active', on);
        x.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
    }
    if(c0 && catSelect){
      cat = c0;
      catSelect.value = c0;
    }
    refreshCounty();
  }

  // Mobile navigation: native details works without JavaScript.
  document.querySelectorAll('.mobile-menu').forEach(function(menu){
    var summary=menu.querySelector('summary');
    menu.querySelectorAll('a').forEach(function(link){
      link.addEventListener('click',function(){menu.open=false;});
    });
    document.addEventListener('keydown',function(ev){
      if(ev.key==='Escape' && menu.open){menu.open=false;summary.focus();}
    });
    document.addEventListener('click',function(ev){
      if(menu.open && !menu.contains(ev.target)){menu.open=false;}
    });
    window.addEventListener('resize',function(){
      if(window.innerWidth>960){menu.open=false;}
    });
  });
})();

// Batch 5: optional preferences and favorites stored only in this browser.
(function(){
  var SAVED_KEY='fhd-saved-v1';
  var COUNTY_KEY='fhd-county-v1';
  var storage;
  var available=false;
  var catalogPromise=null;

  function controls(){return document.querySelectorAll('[data-personal]');}
  function setAvailable(on){
    available=on;
    controls().forEach(function(el){
      if(el.id==='home-county-memory'||el.id==='fieldtrip-memory'){
        if(!on)el.hidden=true;
      }else el.hidden=!on;
    });
    document.documentElement.classList.toggle('personal-storage',on);
    var unavailable=document.getElementById('saved-unavailable');
    if(unavailable)unavailable.hidden=on;
  }
  try{
    storage=window.localStorage;
    var probe='fhd-storage-test';
    storage.setItem(probe,'1');
    storage.removeItem(probe);
    available=true;
  }catch(err){available=false;}

  function readSaved(){
    var raw=storage.getItem(SAVED_KEY);
    if(!raw)return [];
    try{
      var value=JSON.parse(raw);
      return Array.isArray(value)?value.filter(function(x,i,a){return typeof x==='string'&&a.indexOf(x)===i;}):[];
    }catch(err){return [];}
  }
  function writeSaved(ids){
    if(ids.length)storage.setItem(SAVED_KEY,JSON.stringify(ids));
    else storage.removeItem(SAVED_KEY);
  }
  function readCounty(){return storage.getItem(COUNTY_KEY)||'';}
  function writeCounty(slug){
    if(slug)storage.setItem(COUNTY_KEY,slug);
    else storage.removeItem(COUNTY_KEY);
  }

  var live=document.createElement('div');
  live.className='sr-only';
  live.setAttribute('role','status');
  live.setAttribute('aria-live','polite');
  document.body.appendChild(live);

  function fail(){
    setAvailable(false);
    live.textContent='Browser storage is unavailable. This change could not be saved.';
  }
  function run(fn){
    try{fn();}catch(err){fail();}
  }

  if(!available){setAvailable(false);return;}
  setAvailable(true);

  function el(tag,cls,text){
    var node=document.createElement(tag);
    if(cls)node.className=cls;
    if(text)node.textContent=text;
    return node;
  }
  function safeHref(href){
    if(typeof href!=='string')return '/';
    if(href.charAt(0)==='/'&&href.charAt(1)!=='/')return href;
    try{
      var u=new URL(href,window.location.href);
      if(u.protocol==='https:'||u.protocol==='http:')return u.href;
    }catch(err){}
    return '/';
  }

  var field=document.getElementById('fieldtrip-memory');
  var ftSelect=document.getElementById('ft-county');
  var dismissed=false;

  function hasOption(select,value){
    return !!select&&Array.prototype.some.call(select.options,function(o){return o.value===value;});
  }
  function changeFieldCounty(value){
    ftSelect.value=value;
    ftSelect.dispatchEvent(new Event('change',{bubbles:true}));
  }

  function renderCounty(){
    var slug=readCounty();
    document.querySelectorAll('[data-remember-county]').forEach(function(btn){
      var on=slug===btn.getAttribute('data-remember-county');
      var name=btn.getAttribute('data-county-name');
      btn.setAttribute('aria-pressed',on?'true':'false');
      btn.textContent=on?'✓ '+name+' County remembered · Forget':'Remember '+name+' County';
    });

    var home=document.getElementById('home-county-memory');
    if(home){
      var select=document.getElementById('home-change-select');
      var option=Array.prototype.find.call(select.options,function(o){return o.value===slug;});
      home.hidden=!slug||!option;
      if(slug&&option){
        var base=home.getAttribute('data-base')||'/';
        document.getElementById('home-memory-name').textContent=option.getAttribute('data-name');
        document.getElementById('home-memory-providers').href=base+'counties/'+encodeURIComponent(slug)+'/#providers';
        document.getElementById('home-memory-trips').href=base+'field-trips/'+(option.getAttribute('data-trips')==='1'?'?county='+encodeURIComponent(slug):'');
        select.value=slug;
      }
    }

    if(field&&ftSelect){
      var names=JSON.parse(field.getAttribute('data-counties')||'{}');
      var name=Object.prototype.hasOwnProperty.call(names,slug)?names[slug]:'';
      field.hidden=!slug||!name;
      if(!field.hidden){
        var text=document.getElementById('fieldtrip-memory-text');
        var use=document.getElementById('fieldtrip-memory-use');
        var all=document.getElementById('fieldtrip-memory-all');
        var exists=hasOption(ftSelect,slug);
        if(ftSelect.value===slug){
          text.textContent='Your county: '+name+'. Showing field trips for this county.';
          use.hidden=true;
        }else if(exists){
          text.textContent='Your county: '+name+'. Would you like to show field trips for this county?';
          use.textContent='Show '+name+' County';
          use.hidden=false;
        }else{
          text.textContent='Your county: '+name+'. No field trips are listed specifically for this county yet.';
          use.hidden=true;
        }
        all.textContent='See all counties';
        all.hidden=!ftSelect.value;
        if(dismissed&&!ftSelect.value)field.hidden=true;
      }
    }
  }

  document.querySelectorAll('[data-remember-county]').forEach(function(btn){
    btn.addEventListener('click',function(){run(function(){
      var slug=btn.getAttribute('data-remember-county');
      var forget=readCounty()===slug;
      writeCounty(forget?'':slug);
      live.textContent=forget?'County removed from this browser.':btn.getAttribute('data-county-name')+' County saved in this browser.';
      renderCounty();
    });});
  });

  var change=document.getElementById('home-change-save');
  if(change){
    change.addEventListener('click',function(){run(function(){
      writeCounty(document.getElementById('home-change-select').value);
      document.getElementById('home-change-county').open=false;
      renderCounty();
      live.textContent='Remembered county updated.';
    });});
    document.getElementById('home-forget').addEventListener('click',function(){run(function(){
      writeCounty('');
      document.getElementById('home-change-county').open=false;
      renderCounty();
      live.textContent='County removed from this browser.';
    });});
  }

  if(field&&ftSelect){
    document.getElementById('fieldtrip-memory-use').addEventListener('click',function(){run(function(){
      var slug=readCounty();
      if(hasOption(ftSelect,slug)){
        // Clear region so the remembered county's trips are not unintentionally excluded.
        var region=document.getElementById('ft-region');
        ftSelect.value=slug;
        if(region&&region.value){region.value='';region.dispatchEvent(new Event('change',{bubbles:true}));}
        else changeFieldCounty(slug);
      }
      renderCounty();
    });});
    document.getElementById('fieldtrip-memory-all').addEventListener('click',function(){run(function(){
      var clear=document.getElementById('ft-clear');
      if(clear)clear.click();
      else changeFieldCounty('');
      dismissed=true;
      renderCounty();
    });});
    ['change','click','input'].forEach(function(type){
      document.querySelector('main').addEventListener(type,function(ev){
        if(field.contains(ev.target))return;
        setTimeout(function(){run(renderCounty);},0);
      });
    });
    window.addEventListener('popstate',function(){run(renderCounty);});
  }

  var view=document.getElementById('saved-view');
  function renderSaved(){
    if(!view)return;
    var ids=readSaved();
    var list=document.getElementById('saved-list');
    var status=document.getElementById('saved-status');
    var empty=document.getElementById('saved-empty');
    document.getElementById('saved-print').hidden=!ids.length;
    document.getElementById('saved-clear').hidden=!ids.length;
    if(!ids.length){
      list.replaceChildren();
      status.textContent='0 saved items';
      empty.hidden=false;
      document.getElementById('saved-affiliate').hidden=true;
      return;
    }
    empty.hidden=true;
    if(!catalogPromise){
      catalogPromise=fetch(view.getAttribute('data-catalog'),{credentials:'omit',referrerPolicy:'no-referrer',cache:'no-cache'})
        .then(function(r){if(!r.ok)throw new Error('Catalog unavailable');return r.json();});
    }
    catalogPromise.then(function(catalog){run(function(){
      var current=readSaved();
      list.replaceChildren();
      var affiliate=false;
      current.forEach(function(id){
        var item=Object.prototype.hasOwnProperty.call(catalog,id)?catalog[id]:null;
        var card=el('article','card saved-item');
        card.setAttribute('data-saved-item',id);
        if(item){
          card.appendChild(el('p','kicker',item.kind));
          var h=el('h2','saved-title');
          var a=el('a','',item.name);
          a.href=safeHref(item.page);
          h.appendChild(a);
          card.appendChild(h);
          if(item.detail)card.appendChild(el('p','meta',item.detail));
          var links=el('p','saved-item-link');
          var out=el('a','',item.affiliate?'View on Amazon':(item.kind==='Field trip'?'Official program page':'Visit website'));
          out.href=safeHref(item.link);
          out.target='_blank';
          out.rel=item.affiliate?'sponsored noopener':'noopener noreferrer';
          links.appendChild(out);
          if(item.affiliate){
            affiliate=true;
            links.appendChild(document.createTextNode(' '));
            links.appendChild(el('span','affiliate-label','(affiliate link)'));
          }
          card.appendChild(links);
        }else{
          card.appendChild(el('h2','saved-title','This item is no longer listed'));
        }
        var remove=el('button','remember-button saved-remove','Remove');
        remove.type='button';
        remove.setAttribute('aria-label','Remove '+(item?item.name:'unavailable item')+' from saved items');
        remove.addEventListener('click',function(){run(function(){
          writeSaved(readSaved().filter(function(x){return x!==id;}));
          live.textContent='Removed '+(item?item.name:'item')+'.';
          sync();
          status.setAttribute('tabindex','-1');
          status.focus({preventScroll:true});
        });});
        card.appendChild(remove);
        list.appendChild(card);
      });
      status.textContent=current.length+(current.length===1?' saved item':' saved items');
      empty.hidden=!!current.length;
      document.getElementById('saved-affiliate').hidden=!affiliate;
    });}).catch(function(){
      catalogPromise=null;
      status.textContent='Saved item details could not be loaded. Please try again later.';
    });
  }

  function sync(){
    var ids=readSaved();
    document.querySelectorAll('[data-save-id]').forEach(function(btn){
      var on=ids.indexOf(btn.getAttribute('data-save-id'))!==-1;
      btn.setAttribute('aria-pressed',on?'true':'false');
      btn.setAttribute('aria-label',(on?'Remove saved item: ':'Save ')+btn.getAttribute('data-save-name'));
      btn.title=on?'Saved — click to remove':'Save';
    });
    document.querySelectorAll('[data-saved-count]').forEach(function(n){
      n.textContent=ids.length?' ('+ids.length+')':'';
    });
    renderCounty();
    renderSaved();
  }

  document.querySelectorAll('[data-save-id]').forEach(function(btn){
    btn.addEventListener('click',function(){run(function(){
      var id=btn.getAttribute('data-save-id');
      var ids=readSaved();
      var index=ids.indexOf(id);
      if(index===-1)ids.push(id);else ids.splice(index,1);
      writeSaved(ids);
      live.textContent=(index===-1?'Saved ':'Removed ')+btn.getAttribute('data-save-name')+'.';
      sync();
    });});
  });

  if(view){
    document.getElementById('saved-clear').addEventListener('click',function(){run(function(){
      writeSaved([]);
      sync();
      live.textContent='All saved items removed.';
    });});
    document.getElementById('saved-print').addEventListener('click',function(){window.print();});
  }

  window.addEventListener('storage',function(ev){
    if(!ev.key||ev.key===SAVED_KEY||ev.key===COUNTY_KEY)run(sync);
  });
  window.addEventListener('pageshow',function(){run(sync);});
  run(sync);
})();
