const TOKEN=localStorage.getItem("mm_token");if(!TOKEN)location.replace("login.html");
const AUTH={headers:{Authorization:"Bearer "+TOKEN}};
function logout(){localStorage.removeItem("mm_token");localStorage.removeItem("mm_user");location.replace("login.html")}
const I18N={
en:{title:"MandiMitra",sub:"Find the mandi that leaves the most money in your hand, after transport.",crop:"Crop",qty:"Quantity (quintals)",loc:"Your location",adv:"Adjust assumptions",rate:"Transport ₹ per quintal per km",fee:"Market fee %",go:"Find best mandi",net:"Net",km:"km away",
beat:(g,n,m)=>g>0?`Selling at ${m} instead of your nearest mandi (${n}) earns you ₹${g.toLocaleString("en-IN")} more.`:`Your nearest mandi (${n}) is already the best option.`,
best:"Best choice",sell_now:"Sell now: price above 2-week average",steady:"Price steady",wait:"Below average: wait if you can store",sell_soon:"Below average, but perishable: sell soon",
snap:"Sample prices (snapshot), not live market rates.",note:"Demo uses sample prices. Real mandi fees, grades and truck costs vary. Treat results as guidance.",none:"Enter valid values"},
te:{title:"మండీమిత్ర",sub:"రవాణా ఖర్చు తీసేశాక ఎక్కువ లాభం ఇచ్చే మండీని కనుగొనండి.",crop:"పంట",qty:"పరిమాణం (క్వింటాళ్లు)",loc:"మీ ప్రాంతం",adv:"అంచనాలు మార్చండి",rate:"రవాణా ₹ క్వింటాలుకు కి.మీ.కు",fee:"మార్కెట్ ఫీజు %",go:"ఉత్తమ మండీ చూడండి",net:"నికరం",km:"కి.మీ. దూరం",
beat:(g,n,m)=>g>0?`${n} బదులు ${m}లో అమ్మితే ₹${g.toLocaleString("en-IN")} ఎక్కువ వస్తుంది.`:`మీకు దగ్గరి మండీ (${n}) ఇప్పటికే ఉత్తమం.`,
best:"ఉత్తమం",sell_now:"ఇప్పుడే అమ్మండి: ధర సగటు కంటే ఎక్కువ",steady:"ధర స్థిరంగా ఉంది",wait:"సగటు కంటే తక్కువ: నిల్వ చేయగలిగితే ఆగండి",sell_soon:"తక్కువ ధర, కానీ పాడైపోతుంది: త్వరగా అమ్మండి",
snap:"నమూనా ధరలు (స్నాప్‌షాట్), ప్రస్తుత మార్కెట్ ధరలు కావు.",note:"డెమోలో నమూనా ధరలు వాడాం. అసలు ఫీజులు, గ్రేడ్లు, రవాణా ఖర్చులు మారవచ్చు.",none:"సరైన విలువలు ఇవ్వండి"},
hi:{title:"मंडीमित्र",sub:"ट्रांसपोर्ट के बाद सबसे ज़्यादा कमाई वाली मंडी खोजें।",crop:"फसल",qty:"मात्रा (क्विंटल)",loc:"आपकी जगह",adv:"अनुमान बदलें",rate:"ट्रांसपोर्ट ₹ प्रति क्विंटल प्रति किमी",fee:"मंडी शुल्क %",go:"सबसे अच्छी मंडी खोजें",net:"शुद्ध",km:"किमी दूर",
beat:(g,n,m)=>g>0?`${n} की जगह ${m} में बेचने पर ₹${g.toLocaleString("en-IN")} ज़्यादा मिलेंगे।`:`आपकी नज़दीकी मंडी (${n}) ही सबसे अच्छी है।`,
best:"सबसे अच्छी",sell_now:"अभी बेचें: भाव 2 हफ्ते के औसत से ऊपर",steady:"भाव स्थिर",wait:"औसत से कम: रख सकें तो रुकें",sell_soon:"औसत से कम, पर जल्दी खराब: जल्दी बेचें",
snap:"नमूना भाव (स्नैपशॉट), लाइव मंडी भाव नहीं।",note:"डेमो में नमूना भाव हैं। असली शुल्क, ग्रेड और ट्रक खर्च अलग हो सकते हैं।",none:"सही मान दें"}};
const CROPNAMES={tomato:{te:"టమాటా",hi:"टमाटर"},onion:{te:"ఉల్లిపాయ",hi:"प्याज"},potato:{te:"బంగాళదుంప",hi:"आलू"},chilli:{te:"మిర్చి",hi:"मिर्च"},maize:{te:"మొక్కజొన్న",hi:"मक्का"},paddy:{te:"వరి",hi:"धान"},cotton:{te:"పత్తి",hi:"कपास"},turmeric:{te:"పసుపు",hi:"हल्दी"}};

Object.assign(I18N.en,{login:"Log in",register:"Create account",phone:"Phone number (10 digits)",password:"Password",name:"Your name",district:"Your district",welcome:"Welcome back",tag:"Know where to sell before you load the truck.",logout:"Log out",hello:"Namaste",recent:"Your recent searches",norecent:"Your searches will show here.",how:"How we work it out",how1:"We take today's price at every mandi.",how2:"We subtract transport (distance × rate × quantity) and the market fee.",how3:"We rank mandis by the money you keep, and tell you whether to sell now or wait.",bad:"Something went wrong. Try again.",loginTitle:"Log in to MandiMitra",regTitle:"Create your account"});
Object.assign(I18N.te,{login:"లాగిన్",register:"ఖాతా సృష్టించండి",phone:"ఫోన్ నంబర్ (10 అంకెలు)",password:"పాస్‌వర్డ్",name:"మీ పేరు",district:"మీ జిల్లా",logout:"లాగ్ అవుట్",hello:"నమస్కారం",recent:"మీ ఇటీవలి శోధనలు"});
Object.assign(I18N.hi,{login:"लॉग इन",register:"खाता बनाएँ",phone:"फ़ोन नंबर (10 अंक)",password:"पासवर्ड",name:"आपका नाम",district:"आपका ज़िला",logout:"लॉग आउट",hello:"नमस्ते",recent:"आपकी हाल की खोजें"});

const $ = (id) => document.getElementById(id);
let L = localStorage.getItem("mm_lang") || "en";
const T = () => ({ ...I18N.en, ...I18N[L] }); // missing Telugu/Hindi strings fall back to English

const Auth = {
  get token() { return localStorage.getItem("mm_token"); },
  get user() { try { return JSON.parse(localStorage.getItem("mm_user")); } catch { return null; } },
  set(token, user) { localStorage.setItem("mm_token", token); localStorage.setItem("mm_user", JSON.stringify(user)); },
  clear() { localStorage.removeItem("mm_token"); localStorage.removeItem("mm_user"); },
};

async function api(path, { method = "GET", body } = {}) {
  let res;
  try {
    res = await fetch(window.API_BASE + path, { method, body: body ? JSON.stringify(body) : undefined,
      headers: { "Content-Type": "application/json", ...(Auth.token ? { Authorization: "Bearer " + Auth.token } : {}) } });
  } catch { throw Object.assign(new Error("Cannot reach the server. Is the backend running?"), { status: 0 }); }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw Object.assign(new Error(data.error || T().bad), { status: res.status });
  return data;
}

function applyI18n() {
  const t = T();
  document.documentElement.lang = L;
  document.querySelectorAll("[data-t]").forEach((el) => { el.textContent = t[el.dataset.t]; });
}
function initLang() {
  const s = $("lang");
  s.value = L;
  s.onchange = () => { L = s.value; localStorage.setItem("mm_lang", L); applyI18n(); if (window.onLang) onLang(); };
  applyI18n();
}
