(function(){
  function norm(s){return (s||'').toLowerCase().trim();}
  function tokens(q){return norm(q).split(/\s+/).filter(Boolean);}
  function matches(el,toks){var hay=el.getAttribute('data-search')||'';return toks.every(function(t){return hay.indexOf(t)!==-1;});}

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

  // Listing pages filter
  var search=document.getElementById('f-search');
  if(search){
    var cat=document.getElementById('f-category'), su=document.getElementById('f-stepup');
    var cards=document.querySelectorAll('#listings .listing'), cnt=document.getElementById('f-count'), empty=document.getElementById('f-empty');
    function apply(){
      var toks=tokens(search.value), c=cat?cat.value:'', onlySU=su&&su.checked, n=0;
      cards.forEach(function(card){
        var ok=matches(card,toks)&&(!c||card.getAttribute('data-category')===c)&&(!onlySU||card.getAttribute('data-stepup')==='yes');
        card.hidden=!ok; if(ok)n++;
      });
      cnt.textContent='Showing '+n+' of '+cards.length+' listings';
      if(empty)empty.hidden=n!==0;
    }
    search.addEventListener('input',apply); if(cat)cat.addEventListener('change',apply); if(su)su.addEventListener('change',apply);
    apply();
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
})();
