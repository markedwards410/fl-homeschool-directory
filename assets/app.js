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
    var ftRegion=document.getElementById('ft-region'), ftSearch=document.getElementById('ft-search'), ftCards=document.querySelectorAll('#ft-list .ft-card'), ftCount=document.getElementById('ft-count'), ftEmpty=document.getElementById('ft-empty');
    try{
      var qp=new URLSearchParams(window.location.search).get('county');
      if(qp){ftCounty.value=qp;}
    }catch(err){}
    function applyFT(){
      var c=ftCounty.value, reg=ftRegion.value, toks=tokens(ftSearch.value), n=0;
      ftCards.forEach(function(card){
        var ok=(!c||card.getAttribute('data-county')===c||card.getAttribute('data-county')==='statewide'&&c==='statewide')
          &&(!reg||card.getAttribute('data-region')===reg)
          &&matches(card,toks);
        card.hidden=!ok;
        if(ok)n++;
      });
      ftCount.textContent='Showing '+n+' of '+ftCards.length+' field trip programs';
      ftEmpty.hidden=n!==0;
    }
    ftCounty.addEventListener('change',applyFT);
    ftRegion.addEventListener('change',applyFT);
    ftSearch.addEventListener('input',applyFT);
    applyFT();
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
