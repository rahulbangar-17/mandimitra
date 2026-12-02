    (() => {
      const form = document.getElementById('recommendationForm');
      const list = document.getElementById('marketList');
      const rec = document.getElementById('recommendation');
      const notice = document.getElementById('sourceNotice');
      const submit = document.getElementById('submitButton');
      const buttonText = submit.querySelector('span');
      const apiDot = document.getElementById('apiDot');
      const apiStatus = document.getElementById('apiStatus');
      const localApi = ['localhost', '127.0.0.1'].includes(window.location.hostname) ? 'http://127.0.0.1:8000' : '';
      const apiBase = 'https://mandimitra2-3wdcbjgns-the-innovators13.vercel.app';
      const cropLabels = { tomato: 'Tomato', paddy: 'Paddy', chilli: 'Chilli', cotton: 'Cotton', maize: 'Maize' };
      const money = value => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(Number(value) || 0);
      const moneyExact = value => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 2 }).format(Number(value) || 0);
      const number = (value, digits = 0) => new Intl.NumberFormat('en-IN', { maximumFractionDigits: digits }).format(Number(value) || 0);
      const el = (tag, className, text) => {
        const node = document.createElement(tag);
        if (className) node.className = className;
        if (text !== undefined) node.textContent = text;
        return node;
      };
      const setNotice = (kind, message) => {
        notice.className = `notice visible ${kind}`;
        notice.replaceChildren();
        const icon = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        icon.setAttribute('viewBox', '0 0 20 20'); icon.setAttribute('fill', 'none'); icon.setAttribute('aria-hidden', 'true');
        const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        if (kind === 'error') {
          path.setAttribute('d', 'M10 6.2v4.3m0 3h.01M8.4 3.2 2.8 13a1.6 1.6 0 0 0 1.4 2.4h11.6a1.6 1.6 0 0 0 1.4-2.4l-5.6-9.8a1.8 1.8 0 0 0-3.2 0Z');
        } else {
          path.setAttribute('d', 'm4.2 10.3 3.6 3.5 8-8');
        }
        path.setAttribute('stroke', 'currentColor'); path.setAttribute('stroke-width', '1.7'); path.setAttribute('stroke-linecap', 'round'); path.setAttribute('stroke-linejoin', 'round'); icon.append(path);
        notice.append(icon, document.createTextNode(message));
      };
      const setLoading = loading => {
        submit.disabled = loading;
        buttonText.textContent = loading ? 'Comparing…' : 'Compare markets';
        if (loading) {
          list.replaceChildren(); list.append(el('div', 'loading', '')); 
          const loadingNode = list.firstElementChild;
          const spinner = el('span', 'spinner'); spinner.setAttribute('aria-hidden', 'true');
          loadingNode.append(spinner, document.createTextNode('Finding nearby market prices…'));
        }
      };
      const createRecommendation = (data, crop, quantity) => {
        const best = data.markets[0];
        rec.hidden = false;
        rec.replaceChildren();
        const left = el('div');
        const label = el('div', 'rec-label');
        const star = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        star.setAttribute('viewBox', '0 0 20 20'); star.setAttribute('fill', 'none'); star.setAttribute('aria-hidden', 'true');
        const p = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        p.setAttribute('d', 'm10 2.5 2.2 4.6 5.1.7-3.7 3.6.9 5.1-4.5-2.4-4.5 2.4.9-5.1-3.7-3.6 5.1-.7L10 2.5Z'); p.setAttribute('stroke', 'currentColor'); p.setAttribute('stroke-width', '1.5'); p.setAttribute('stroke-linejoin', 'round'); star.append(p);
        label.append(star, document.createTextNode('Best estimated return'));
        left.append(label, el('div', 'rec-market', best.name), el('div', 'rec-sub', `${best.district} district · ${number(best.km)} km from ${data.origin}`));
        const right = el('div', 'rec-total');
        right.append(el('span', '', `Estimated proceeds for ${number(quantity, 1)} quintals`), el('strong', '', money(best.total)));
        rec.append(left, right);
      };
      const createMarketCard = (market, index, quantity) => {
        const card = el('article', `market-card${index === 0 ? ' best' : ''}`);
        const main = el('div', 'market-main');
        const rank = el('div', 'rank', String(index + 1)); rank.setAttribute('aria-label', `Rank ${index + 1}`);
        const nameBlock = el('div');
        const nameLine = el('div', 'market-name-line');
        nameLine.append(el('span', 'market-name', market.name));
        if (index === 0) nameLine.append(el('span', 'tag', 'Recommended'));
        nameBlock.append(nameLine, el('div', 'district', `${market.district} district`));
        const price = el('div', 'market-price'); price.append(el('strong', '', money(market.price)), el('span', '', 'market price / quintal'));
        main.append(rank, nameBlock, price);

        const metrics = el('div', 'market-metrics');
        const travel = el('div', 'metric'); travel.append(el('span', '', 'Route distance'), el('strong', '', `${number(market.km)} km`));
        const transport = el('div', 'metric'); transport.append(el('span', '', 'Est. transport / q'), el('strong', '', moneyExact(Number(market.km) * Number(document.getElementById('transportRate').value))));
        const trend = el('div', 'metric'); trend.append(el('span', '', '7-day price change'));
        let trendValue = 'Not available';
        let trendClass = '';
        if (market.trend !== null && market.trend !== undefined) {
          const amount = Number(market.trend);
          trendValue = `${amount > 0 ? '+' : ''}${number(amount, 1)}%`;
          trendClass = amount > 0 ? 'trend-up' : amount < 0 ? 'trend-down' : '';
        }
        trend.append(el('strong', trendClass, trendValue));
        metrics.append(travel, transport, trend);

        const bottom = el('div', 'market-bottom');
        const net = el('div', 'net-label'); net.append(document.createTextNode('Net after transport'), el('strong', 'net-value', `${moneyExact(market.net)} / q`));
        const total = el('div', 'total-value'); total.append(el('small', '', `Est. total · ${number(quantity, 1)} q`), document.createTextNode(money(market.total)));
        bottom.append(net, total);
        card.append(main, metrics, bottom);
        return card;
      };
      const showError = message => {
        rec.hidden = true;
        list.replaceChildren();
        const empty = el('div', 'empty', message);
        list.append(empty);
        setNotice('error', 'The price service could not complete this comparison. Check that the MandiMitra backend is running, then try again.');
        apiDot.classList.remove('online'); apiStatus.textContent = 'Price service unavailable';
      };
      async function loadRecommendations() {
        if (!form.reportValidity()) return;
        const formData = new FormData(form);
        const crop = String(formData.get('crop'));
        const quantity = Number(formData.get('quantity'));
        const params = new URLSearchParams({
          crop,
          origin: String(formData.get('origin')),
          quantity: String(quantity),
          transport_rate: String(formData.get('transport_rate'))
        });
        setLoading(true);
        notice.className = 'notice';
        try {
          const response = await fetch(
  `${apiBase}/api/recommendations?${params.toString()}`,
  { headers: { Accept: 'application/json' } }
);

const responseText = await response.text();
let data = {};

try {
  data = JSON.parse(responseText);
} catch {
  console.error('Backend returned non-JSON:', responseText);
}

console.log('API status:', response.status);
console.log('API response:', data);
          if (!response.ok) throw new Error(data.detail || `Request failed (${response.status})`);
          if (!Array.isArray(data.markets) || data.markets.length === 0) throw new Error('No market prices are available for this crop yet.');
          apiDot.classList.add('online'); apiStatus.textContent = 'Price service connected';
          createRecommendation(data, crop, quantity);
          list.replaceChildren(...data.markets.map((market, index) => createMarketCard(market, index, quantity)));
          document.getElementById('resultsSubtitle').textContent = `${data.markets.length} markets ranked by estimated net price per quintal for ${number(quantity, 1)} q of ${cropLabels[crop] || crop}.`;
          const updated = data.updated_at ? new Date(data.updated_at) : null;
          document.getElementById('updatedAt').textContent = updated && !Number.isNaN(updated.valueOf()) ? `Checked ${new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short' }).format(updated)}` : '';
          if (data.source === 'data.gov.in') {
            setNotice('live', 'Showing prices received from data.gov.in. Mandi rates can change during the day; confirm with the market before travelling.');
          } else {
            setNotice('demo', 'Showing illustrative demo prices. Add a working data.gov.in connection to the backend to use live market prices.');
          }
        } catch (error) {
          showError(error instanceof TypeError ? `Can’t reach the MandiMitra API at ${apiBase}. Start the backend and try again.` : error.message);
        } finally {
          setLoading(false);
        }
      }
      form.addEventListener('submit', event => { event.preventDefault(); loadRecommendations(); });
      loadRecommendations();
    })();
