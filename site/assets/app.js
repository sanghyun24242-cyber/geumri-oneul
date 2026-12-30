(function(){
  const fmt = n => Math.round(n).toLocaleString('ko-KR');
  function depositCalc(){
    const p = Number(document.getElementById('dep-principal').value.replace(/[^0-9]/g,'')) || 0;
    const m = Number(document.getElementById('dep-months').value) || 12;
    const r = (Number(document.getElementById('dep-rate').value) || 0) / 100;
    const method = document.getElementById('dep-method').value;
    const taxRate = (Number(document.getElementById('dep-tax').value) || 0) / 100;
    let gross;
    if (method === 'compound') { gross = p * (Math.pow(1 + r/12, m) - 1); }
    else { gross = p * r * (m/12); }
    const tax = gross * taxRate;
    const net = gross - tax;
    document.getElementById('dep-out-gross').textContent = fmt(gross) + '원';
    document.getElementById('dep-out-tax').textContent = '-' + fmt(tax) + '원';
    document.getElementById('dep-out-net').textContent = fmt(net) + '원';
    document.getElementById('dep-out-total').textContent = fmt(p + net) + '원';
    document.getElementById('dep-out-rate').textContent = ((net / (p || 1)) * 100).toFixed(2) + '%';
  }
  function savingCalc(){
    const monthly = Number(document.getElementById('sav-monthly').value.replace(/[^0-9]/g,'')) || 0;
    const m = Number(document.getElementById('sav-months').value) || 12;
    const r = (Number(document.getElementById('sav-rate').value) || 0) / 100;
    const method = document.getElementById('sav-method').value;
    const taxRate = (Number(document.getElementById('sav-tax').value) || 0) / 100;
    let gross = 0;
    if (method === 'compound') {
      for (let k=1;k<=m;k++){ gross += monthly * (Math.pow(1 + r/12, k) - 1); }
    } else {
      for (let k=1;k<=m;k++){ gross += monthly * r * ((m - k + 1) / 12); }
    }
    const tax = gross * taxRate;
    const net = gross - tax;
    const paid = monthly * m;
    document.getElementById('sav-out-paid').textContent = fmt(paid) + '원';
    document.getElementById('sav-out-gross').textContent = fmt(gross) + '원';
    document.getElementById('sav-out-tax').textContent = '-' + fmt(tax) + '원';
    document.getElementById('sav-out-net').textContent = fmt(net) + '원';
    document.getElementById('sav-out-total').textContent = fmt(paid + net) + '원';
  }
  function wire(id, fn){
    const root = document.getElementById(id);
    if(!root) return;
    root.querySelectorAll('input,select').forEach(el => el.addEventListener('input', fn));
    fn();
  }
  wire('dep-calc', depositCalc);
  wire('sav-calc', savingCalc);

  // 정렬/필터 (랭킹 표)
  document.querySelectorAll('[data-table]').forEach(tbl => {
    const tbody = tbl.querySelector('tbody');
    const rows = Array.from(tbody.querySelectorAll('tr'));
    document.querySelectorAll('[data-filter-for="'+tbl.id+'"] button').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('[data-filter-for="'+tbl.id+'"] button').forEach(b=>b.classList.remove('active'));
        btn.classList.add('active');
        const f = btn.dataset.filter;
        rows.forEach(tr => { tr.style.display = (f === 'all' || tr.dataset.method === f) ? '' : 'none'; });
      });
    });
  });
})();
