// Gera apresentacao/SIPREV_apresentacao.pptx.
// Rodar dentro de apresentacao/: npm install, depois npm run build
// (gera os slides e, em seguida, finalizar.ps1 aplica animações e transições pelo PowerPoint).
//
// Convenção das animações: o objectName de cada forma é "aNN_efeito_id".
// NN é a ordem de entrada no slide (formas com o mesmo NN entram juntas);
// formas sem esse prefixo (títulos, rodapé, fundo) já aparecem com o slide.
const path = require("path");
const React = require("react");
const { renderToStaticMarkup } = require("react-dom/server");
const sharp = require("sharp");
const pptxgen = require("pptxgenjs");
const Fi = require("react-icons/fi");

const IMG = path.join(__dirname, "..", "maintenance-ai", "docs", "img");
const OUT = path.resolve(process.argv[2] || path.join(__dirname, "SIPREV_apresentacao.pptx"));

// Mesmas cores da capa do TCC e do painel: fundo azul-noite, cor forte só para status.
const K = {
  bg: "0A1120", surface: "111C31", surface2: "16233D", line: "22314D",
  fg: "F1F5F9", fg2: "B6C2D4", muted: "7D8BA3", accent: "3B82F6", accentDeep: "1D3A6E",
  normal: "16A34A", atencao: "CA8A04", alto: "EA580C", critico: "DC2626",
};
// Fontes que vêm com o Windows 10/11: Bahnschrift (estilo DIN, industrial) nos títulos e números, Segoe UI no texto.
const HEAD = "Bahnschrift SemiBold";
const FONT = "Segoe UI";
const STATUS = [K.normal, K.atencao, K.alto, K.critico];

// ---------- imagens geradas (fundos e ícones) ----------
async function svgPng(svg, w, h) {
  const buf = await sharp(Buffer.from(svg)).resize(w, h).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}
function fundoSvg(glow) {
  const lines = [];
  for (let x = 0; x <= 1920; x += 48) lines.push(`<line x1="${x}" y1="0" x2="${x}" y2="1080"/>`);
  for (let y = 0; y <= 1080; y += 48) lines.push(`<line x1="0" y1="${y}" x2="1920" y2="${y}"/>`);
  return `<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080">
    <defs><radialGradient id="g" cx="0.8" cy="0.35" r="0.6">
      <stop offset="0" stop-color="#3B82F6" stop-opacity="${glow}"/><stop offset="1" stop-color="#3B82F6" stop-opacity="0"/>
    </radialGradient></defs>
    <rect width="1920" height="1080" fill="#${K.bg}"/>
    <g stroke="#94A3B8" stroke-opacity="0.05" stroke-width="1">${lines.join("")}</g>
    <rect width="1920" height="1080" fill="url(#g)"/>
  </svg>`;
}
const iconCache = {};
async function icone(nome, cor) {
  const key = nome + cor;
  if (!iconCache[key]) {
    const svg = renderToStaticMarkup(React.createElement(Fi[nome], { color: "#" + cor, size: 256, strokeWidth: 2 }));
    iconCache[key] = await svgPng(svg, 256, 256);
  }
  return iconCache[key];
}

(async () => {
  const BG = await svgPng(fundoSvg(0.07), 1920, 1080);
  const BG_HERO = await svgPng(fundoSvg(0.18), 1920, 1080);

  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE"; // 13,33 x 7,5 pol.
  pres.title = "SIPREV — Sistema Inteligente de Previsão de Falhas";
  pres.author = "Douglas Penido";

  const rodape = { text: { text: "SIPREV", options: { x: 0.6, y: 7.0, w: 3, h: 0.3, fontFace: FONT, fontSize: 10, color: K.muted, bold: true, charSpacing: 2, margin: 0 } } };
  const numero = { x: 12.2, y: 7.0, w: 0.55, h: 0.3, fontFace: FONT, fontSize: 10, color: K.muted, align: "right" };
  pres.defineSlideMaster({ title: "Conteudo", background: { data: BG }, objects: [rodape], slideNumber: numero });
  pres.defineSlideMaster({ title: "Destaque", background: { data: BG_HERO }, objects: [] });

  // ---------- helpers ----------
  let uid = 0;
  // tag opcional para o acabamento do finalizar.ps1: card (degradê), glow (brilho), gradtext (texto em degradê)
  const A = (g, ef = "fade", tag) => `a${String(g).padStart(2, "0")}_${ef}_${++uid}` + (tag ? `_${tag}` : "");
  let nSlide = 1; // a capa é o slide 1
  const sombra = () => ({ type: "outer", color: "000000", blur: 16, offset: 6, angle: 90, opacity: 0.45 });

  function slide(titulo, eyebrow, notas) {
    const s = pres.addSlide({ masterName: "Conteudo" });
    // número grande e apagado no canto: marca a seção sem competir com o título
    if (++nSlide && titulo && titulo.length <= 42) s.addText(String(nSlide).padStart(2, "0"), { x: 9.9, y: 0.1, w: 2.85, h: 1.5, fontFace: HEAD, fontSize: 110, color: "131F36", align: "right", valign: "top", margin: 0, isTextBox: true });
    if (eyebrow) s.addText(eyebrow.toUpperCase(), { x: 0.6, y: 0.4, w: 10, h: 0.3, fontFace: HEAD, fontSize: 12, color: K.accent, charSpacing: 3, margin: 0, isTextBox: true });
    if (titulo) s.addText(titulo, { x: 0.6, y: 0.7, w: 12.1, h: 0.8, fontFace: HEAD, fontSize: 36, color: K.fg, margin: 0, isTextBox: true });
    if (notas) s.addNotes(notas);
    return s;
  }
  function txt(s, text, o) {
    // títulos de card e números grandes (negrito a partir de 17 pt) usam a fonte de título
    if (o.bold && (o.fontSize || 15) >= 17) o = Object.assign({}, o, { fontFace: HEAD, bold: false });
    s.addText(text, Object.assign({ fontFace: FONT, color: K.fg2, fontSize: 15, margin: 0, valign: "top", isTextBox: true }, o));
  }
  function card(s, x, y, w, h, g, o = {}) {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x, y, w, h, rectRadius: 0.14, objectName: A(g, o.ef || "float", "card"),
      fill: { color: o.fill || K.surface }, line: { color: o.line || K.line, width: 1 }, shadow: sombra(),
    });
  }
  // Ícone dentro de um círculo translúcido da mesma cor
  async function selo(s, x, y, d, nome, cor, g, ef = "fade") {
    s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, objectName: A(g, ef), fill: { color: cor, transparency: 82 }, line: { color: cor, width: 1.25 } });
    const p = d * 0.25;
    s.addImage({ data: await icone(nome, cor), x: x + p, y: y + p, w: d - 2 * p, h: d - 2 * p, objectName: A(g, ef) });
  }
  function bolinha(s, x, y, d, cor, g, ef = "zoom") {
    s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, objectName: A(g, ef), fill: { color: cor }, line: { color: cor, width: 0 } });
  }
  function numeroCirculo(s, n, x, y, d, g, ef = "zoom") {
    s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, objectName: A(g, ef, "glow"), fill: { color: K.accent }, line: { color: "FFFFFF", width: 1.5 }, shadow: sombra() });
    txt(s, String(n), { x, y, w: d, h: d, fontSize: d > 0.4 ? 16 : 13, bold: true, color: "FFFFFF", align: "center", valign: "middle", objectName: A(g, ef) });
  }
  function barrasStatus(s, x, y, g) {
    STATUS.forEach((c, i) => s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x + i * 1.05, y, w: 0.95, h: 0.08, rectRadius: 0.04, objectName: A(g, "wipe"), fill: { color: c }, line: { color: c, width: 0 } }));
  }
  // Print do painel dentro de uma janela de navegador. Devolve a altura total.
  function janela(s, file, x, y, w, g) {
    const barra = 0.34, pad = 0.06, iw = w - 2 * pad, ih = iw / 1.6; // prints têm 1600x1000
    const h = barra + ih + pad;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.1, objectName: A(g, "float"), fill: { color: "1A2740" }, line: { color: "2B3D5E", width: 1 }, shadow: sombra() });
    ["FF5F57", "FEBC2E", "28C840"].forEach((c, i) => s.addShape(pres.shapes.OVAL, { x: x + 0.16 + i * 0.17, y: y + 0.12, w: 0.1, h: 0.1, objectName: A(g, "float"), fill: { color: c }, line: { color: c, width: 0 } }));
    const uw = Math.min(2.2, w * 0.4);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x + (w - uw) / 2, y: y + 0.07, w: uw, h: 0.2, rectRadius: 0.1, objectName: A(g, "float"), fill: { color: K.bg }, line: { color: K.bg, width: 0 } });
    txt(s, "localhost:8501", { x: x + (w - uw) / 2, y: y + 0.07, w: uw, h: 0.2, fontSize: 9, color: K.muted, align: "center", valign: "middle", objectName: A(g, "float") });
    s.addImage({ path: path.join(IMG, file), x: x + pad, y: y + barra, w: iw, h: ih, objectName: A(g, "float") });
    return { h, ix: x + pad, iy: y + barra, iw, ih };
  }

  // Print do sistema ocupando o slide inteiro (16:9, sem rodapé)
  function telaCheia(file, alt, notas) {
    const s = pres.addSlide({ masterName: "Destaque" });
    nSlide++;
    s.addImage({ path: path.join(IMG, file), x: 0, y: 0, w: 13.333, h: 7.5, altText: alt });
    s.addNotes(notas);
  }

  // ===== 1 — Capa =====
  {
    const s = pres.addSlide({ masterName: "Destaque" });
    s.addNotes("Apresentar o SIPREV: um sistema que usa Machine Learning sobre o histórico de manutenção para indicar quais equipamentos têm mais chance de falhar, e em que ordem agir.");
    txt(s, "TRABALHO DE CONCLUSÃO DE CURSO", { x: 0.8, y: 0.7, w: 8, h: 0.3, fontSize: 12, color: K.accent, bold: true, charSpacing: 3, objectName: A(1) });
    txt(s, "SIPREV", { x: 0.8, y: 1.3, w: 8, h: 1.85, fontSize: 112, bold: true, color: K.fg, objectName: A(2, "float", "gradtext") });
    txt(s, "Sistema Inteligente de Previsão de Falhas", { x: 0.8, y: 3.1, w: 8, h: 0.5, fontSize: 26, color: K.fg2, objectName: A(3, "float") });
    txt(s, "Machine Learning para prever quais equipamentos vão falhar e planejar a manutenção antes da quebra", { x: 0.8, y: 4.0, w: 6.6, h: 0.9, fontSize: 18, color: K.muted, objectName: A(4) });
    barrasStatus(s, 0.8, 5.15, 5);
    txt(s, "Douglas Penido", { x: 0.8, y: 5.7, w: 6, h: 0.4, fontSize: 18, bold: true, color: K.fg, objectName: A(6) });
    txt(s, "Arthur Maia", { x: 0.8, y: 6.15, w: 6, h: 0.4, fontSize: 18, bold: true, color: K.fg, objectName: A(6) });

    // "monitor" de um equipamento, como na capa do TCC
    const g = 7;
    card(s, 8.4, 1.45, 4.3, 4.4, g, { fill: "111D34" });
    await selo(s, 8.75, 1.75, 0.5, "FiSettings", K.fg2, g, "float");
    txt(s, "M-201 · Motor", { x: 9.4, y: 1.8, w: 2.2, h: 0.4, fontSize: 18, bold: true, color: K.fg, objectName: A(g, "float") });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 11.2, y: 1.82, w: 1.2, h: 0.36, rectRadius: 0.18, objectName: A(g, "float"), fill: { color: K.critico }, line: { color: K.critico, width: 0 } });
    txt(s, "Crítico", { x: 11.2, y: 1.82, w: 1.2, h: 0.36, fontSize: 13, bold: true, color: "FFFFFF", align: "center", valign: "middle", objectName: A(g, "float") });
    txt(s, "88", { x: 8.75, y: 2.4, w: 3, h: 1.4, fontSize: 92, bold: true, color: K.critico, objectName: A(8, "zoom", "glow") });
    txt(s, "índice de risco (0–100)", { x: 8.75, y: 3.8, w: 3.5, h: 0.3, fontSize: 13, color: K.muted, objectName: A(8, "fade") });
    [[30, K.normal], [30, K.atencao], [20, K.alto], [20, K.critico]].reduce((x, [v, c]) => {
      const w = 3.6 * v / 100;
      s.addShape(pres.shapes.RECTANGLE, { x, y: 4.35, w: w - 0.03, h: 0.14, objectName: A(9, "wipe"), fill: { color: c }, line: { color: c, width: 0 } });
      return x + w;
    }, 8.75);
    s.addShape(pres.shapes.ISOSCELES_TRIANGLE, { x: 8.75 + 3.6 * 0.88 - 0.09, y: 4.56, w: 0.18, h: 0.14, objectName: A(10, "float"), fill: { color: K.fg }, line: { color: K.fg, width: 0 } });
    await selo(s, 8.75, 5.0, 0.4, "FiZap", K.critico, 11);
    txt(s, "Ação: intervenção imediata", { x: 9.3, y: 5.04, w: 3.2, h: 0.35, fontSize: 15, color: K.fg, valign: "middle", objectName: A(11) });
  }

  // ===== 2 — Problema =====
  {
    const s = slide("Manutenção que só age depois da quebra custa caro", "O problema",
      "Hoje a manutenção reage à quebra. Isso gera paradas sem aviso, custo de corretiva e uma priorização que depende de quem está de plantão.");
    const itens = [
      ["FiAlertTriangle", K.critico, "Paradas inesperadas", "A falha interrompe a produção sem aviso e a equipe trabalha no improviso."],
      ["FiDollarSign", K.alto, "Custo da corretiva", "Reparo urgente, peças de última hora e máquina parada pesam no orçamento."],
      ["FiShuffle", K.atencao, "Prioridade no feeling", "Sem um critério único, cada pessoa decide por conta própria o que olhar primeiro."],
    ];
    for (const [i, [ic, c, t, d]] of itens.entries()) {
      const x = 0.6 + i * 4.1, g = i + 1;
      card(s, x, 1.9, 3.8, 3.3, g);
      await selo(s, x + 0.4, 2.3, 0.75, ic, c, g, "float");
      txt(s, t, { x: x + 0.4, y: 3.3, w: 3.0, h: 0.5, fontSize: 22, bold: true, color: K.fg, objectName: A(g, "float") });
      txt(s, d, { x: x + 0.4, y: 3.85, w: 3.0, h: 1.2, fontSize: 16, objectName: A(g, "float") });
    }
    card(s, 0.6, 5.55, 12.1, 0.95, 4, { fill: K.accentDeep, line: K.accent });
    await selo(s, 0.9, 5.75, 0.55, "FiHelpCircle", "FFFFFF", 4, "float");
    txt(s, [{ text: "Pergunta do projeto: ", options: { bold: true, color: "FFFFFF" } }, { text: "dá para usar o histórico de manutenção para saber quem vai falhar antes da falha?", options: { color: K.fg } }],
      { x: 1.65, y: 5.55, w: 10.8, h: 0.95, fontSize: 18, valign: "middle", objectName: A(4, "float") });
  }

  // ===== 3 — Solução =====
  {
    const s = slide("O que o SIPREV entrega", "A solução",
      "Seis entregas ligadas à mesma fila de prioridade. A prioridade soma o índice de risco ao peso da criticidade (Alta +30, Média +15, Baixa +5), e cada status tem um prazo de ação.");
    const itens = [
      ["FiActivity", "Índice de risco", "De 0 a 100 por equipamento, com o motivo: quais sensores e fatores mais pesam."],
      ["FiList", "Prioridade única", "Risco + criticidade numa só fila, a mesma em todas as telas e no assistente."],
      ["FiCalendar", "Plano com prazos", "Prazo por status: Crítico imediato, Alto risco 7 dias, Atenção 21, Normal 60."],
      ["FiBarChart2", "Indicadores", "MTBF, MTTR, disponibilidade, paradas e custos por tipo de manutenção."],
      ["FiMonitor", "Painel web", "7 telas com filtros por área, tipo e criticidade, no formato brasileiro."],
      ["FiMessageSquare", "Assistente", "Chat em português que responde com os dados do sistema, sem inventar números."],
    ];
    for (const [i, [ic, t, d]] of itens.entries()) {
      const col = i % 3, row = Math.floor(i / 3), g = i + 1;
      const x = 0.6 + col * 4.1, y = 1.85 + row * 2.5;
      card(s, x, y, 3.8, 2.2, g);
      await selo(s, x + 0.35, y + 0.32, 0.62, ic, K.accent, g, "float");
      txt(s, t, { x: x + 1.15, y: y + 0.4, w: 2.55, h: 0.45, fontSize: 20, bold: true, color: K.fg, objectName: A(g, "float") });
      txt(s, d, { x: x + 0.35, y: y + 1.12, w: 3.15, h: 1.0, fontSize: 15, objectName: A(g, "float") });
    }
  }

  // ===== 4 — Pipeline =====
  {
    const s = slide("Como funciona: do histórico ao alerta", "Arquitetura",
      "O pipeline roda de ponta a ponta com python main.py. Cuidados do modelo: treina com o passado e testa com o recente, não usa nada que só se sabe depois da falha, precisa vencer o baseline e é escolhido por recall, não por acurácia.");
    const passos = [
      ["FiDatabase", "Histórico", "manutencao.csv"],
      ["FiFilter", "Limpeza", "duplicados, nulos, datas e valores impossíveis"],
      ["FiSliders", "Variáveis", "só o que se sabe antes da falha"],
      ["FiCpu", "Modelo de ML", "Baseline × Random Forest × XGBoost"],
      ["FiTrendingUp", "Risco", "índice 0–100, motivo, prioridade e alertas"],
      ["FiMonitor", "Entrega", "SQLite → painel, assistente e Power BI"],
    ];
    const colW = 12.1 / 6, d = 1.05, cy = 2.95;
    const cx = i => 0.6 + i * colW + colW / 2;
    s.addShape(pres.shapes.LINE, { x: cx(0), y: cy, w: cx(5) - cx(0), h: 0, objectName: A(1, "wipe"), line: { color: K.line, width: 2.5, dashType: "dash" } });
    for (const [i, [ic, t, desc]] of passos.entries()) {
      const g = i + 2, x = cx(i) - d / 2, destaque = i === 3;
      s.addShape(pres.shapes.OVAL, { x, y: cy - d / 2, w: d, h: d, objectName: A(g, "zoom", destaque ? "glow" : undefined), fill: { color: destaque ? K.accent : K.surface2 }, line: { color: K.accent, width: 2 }, shadow: sombra() });
      s.addImage({ data: await icone(ic, destaque ? "FFFFFF" : K.accent), x: x + 0.28, y: cy - d / 2 + 0.28, w: d - 0.56, h: d - 0.56, objectName: A(g, "zoom") });
      txt(s, String(i + 1).padStart(2, "0"), { x: cx(i) - 0.9, y: cy + 0.7, w: 1.8, h: 0.3, fontSize: 12, bold: true, color: K.accent, align: "center", objectName: A(g, "float") });
      txt(s, t, { x: cx(i) - 0.95, y: cy + 1.0, w: 1.9, h: 0.75, fontSize: 18, bold: true, color: K.fg, align: "center", objectName: A(g, "float") });
      txt(s, desc, { x: cx(i) - 0.95, y: cy + 1.7, w: 1.9, h: 0.9, fontSize: 13, align: "center", objectName: A(g, "float") });
    }
    card(s, 0.6, 5.85, 12.1, 0.75, 8, { fill: K.surface });
    await selo(s, 0.85, 5.97, 0.5, "FiShield", K.normal, 8, "float");
    txt(s, [{ text: "Para o modelo não se enganar: ", options: { bold: true, color: K.fg } }, { text: "treino no passado e teste no recente · sem vazamento de dados · precisa vencer o baseline · escolhido por recall", options: {} }],
      { x: 1.55, y: 5.85, w: 11, h: 0.75, fontSize: 15, valign: "middle", objectName: A(8, "float") });
  }

  // ===== Modelos de ML =====
  {
    const s = slide("Três modelos, uma regra: vencer o baseline", "Modelos de Machine Learning",
      "Os três recebem as mesmas variáveis: vibração e temperatura comparadas ao normal do tipo, horas de operação, dias desde a última manutenção e falhas anteriores. O baseline não olha nada disso: só repete a proporção de falhas do histórico. Ele é a régua mínima; um modelo que não o vence não serve. A Random Forest ganhou e está em uso.");
    const modelos = [
      ["FiTarget", K.muted, "Baseline", "o palpite",
        "Não olha os sensores: “chuta” falha na mesma proporção do histórico. É a régua mínima de comparação.",
        "7,9%", K.muted, false],
      ["FiGitMerge", K.accent, "Random Forest", "a votação",
        "Centenas de árvores de decisão, cada uma treinada com uma parte dos dados (“a vibração está acima do normal?”). O resultado é a votação delas.",
        "83,2%", K.normal, true],
      ["FiLayers", K.atencao, "XGBoost", "a correção em série",
        "Também usa árvores, mas uma depois da outra: cada árvore nova corrige os erros das anteriores.",
        "57,9%", K.atencao, false],
    ];
    for (const [i, [ic, cor, nome, apelido, desc, recall, corR, emUso]] of modelos.entries()) {
      const x = 0.6 + i * 4.1, g = i + 1;
      card(s, x, 1.8, 3.8, 3.75, g, emUso ? { fill: "13284A", line: K.accent } : {});
      await selo(s, x + 0.3, 2.05, 0.62, ic, cor, g, "float");
      txt(s, nome, { x: x + 1.1, y: 2.05, w: 2.6, h: 0.4, fontSize: 21, bold: true, color: K.fg, objectName: A(g, "float") });
      txt(s, apelido, { x: x + 1.1, y: 2.45, w: 2.6, h: 0.3, fontSize: 13, color: K.muted, italic: true, objectName: A(g, "float") });
      txt(s, desc, { x: x + 0.3, y: 2.95, w: 3.2, h: 1.6, fontSize: 14, objectName: A(g, "float") });
      txt(s, recall, { x: x + 0.3, y: 4.6, w: 1.7, h: 0.6, fontSize: 30, bold: true, color: corR, objectName: A(g, "float") });
      txt(s, "das falhas\ndetectadas", { x: x + 1.95, y: 4.68, w: 1.6, h: 0.5, fontSize: 12, color: K.muted, objectName: A(g, "float") });
      if (emUso) {
        s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x + 2.45, y: 1.6, w: 1.15, h: 0.34, rectRadius: 0.17, objectName: A(g, "zoom", "glow"), fill: { color: K.accent }, line: { color: K.accent, width: 0 } });
        txt(s, "em uso", { x: x + 2.45, y: 1.6, w: 1.15, h: 0.34, fontSize: 12, bold: true, color: "FFFFFF", align: "center", valign: "middle", objectName: A(g, "zoom") });
      }
    }
    card(s, 0.6, 5.85, 12.1, 0.85, 4, { fill: K.accentDeep, line: K.accent });
    await selo(s, 0.85, 6.02, 0.5, "FiCheckCircle", "FFFFFF", 4, "float");
    txt(s, [{ text: "Precisa vencer o baseline: ", options: { bold: true, color: "FFFFFF" } }, { text: "modelo com recall pior que o palpite é eliminado. Entre os aprovados, vence o melhor PR-AUC na validação (empate → o mais simples).", options: { color: K.fg } }],
      { x: 1.55, y: 5.85, w: 11, h: 0.85, fontSize: 15, valign: "middle", objectName: A(4, "float") });
  }

  // ===== Como ler o índice =====
  {
    const s = slide("Como ler o índice de risco", "Índice de risco",
      "O modelo olha os sensores e o histórico de cada equipamento e devolve uma nota de 0 a 100. A nota cai numa de quatro faixas, e cada faixa tem um prazo de ação. A fila final soma a criticidade: por isso o M-201, com índice um pouco menor, vem antes do AG-401.");
    txt(s, "O modelo lê os sensores e o histórico de cada equipamento e dá uma nota de 0 a 100. Quanto maior a nota, mais cedo a equipe deve olhar.",
      { x: 0.6, y: 1.6, w: 12.1, h: 0.45, fontSize: 16, color: K.fg2, objectName: A(1) });
    const x0 = 0.6, W = 12.1, by = 2.95, bh = 0.5;
    const faixas = [[0, 30, "Normal", "0–29", K.normal, "revisar em 60 dias"], [30, 60, "Atenção", "30–59", K.atencao, "em 21 dias"], [60, 80, "Alto risco", "60–79", K.alto, "em 7 dias"], [80, 100, "Crítico", "80–100", K.critico, "intervenção imediata"]];
    for (const [a, b, nome, faixa, cor, prazo] of faixas) {
      const x = x0 + W * a / 100, w = W * (b - a) / 100;
      s.addShape(pres.shapes.RECTANGLE, { x, y: by, w: w - 0.04, h: bh, objectName: A(2, "wipe"), fill: { color: cor }, line: { color: cor, width: 0 } });
      txt(s, `${nome}  ${faixa}`, { x, y: by, w: w - 0.04, h: bh, fontSize: 14, bold: true, color: "FFFFFF", align: "center", valign: "middle", objectName: A(2, "wipe") });
      txt(s, prazo, { x, y: by + bh + 0.08, w: w - 0.04, h: 0.3, fontSize: 13, color: K.fg2, align: "center", objectName: A(3) });
    }
    // exemplos reais marcados na escala
    const ex = [["P-104", 30], ["C-302", 45], ["P-102", 78], ["M-201", 88]];
    for (const [eq, v] of ex) {
      const cx = x0 + W * v / 100;
      txt(s, `${eq} · ${v}`, { x: cx - 0.7, y: by - 0.58, w: 1.4, h: 0.3, fontSize: 13, bold: true, color: K.fg, align: "center", objectName: A(4, "float") });
      s.addShape(pres.shapes.ISOSCELES_TRIANGLE, { x: cx - 0.09, y: by - 0.22, w: 0.18, h: 0.14, rotate: 180, objectName: A(4, "float"), fill: { color: K.fg }, line: { color: K.fg, width: 0 } });
    }

    // exemplo 1: o que o índice diz
    card(s, 0.6, 4.1, 5.9, 2.6, 5);
    await selo(s, 0.9, 4.35, 0.55, "FiSearch", K.critico, 5, "float");
    txt(s, "Exemplo: M-201 (motor)", { x: 1.6, y: 4.42, w: 4.7, h: 0.4, fontSize: 19, bold: true, color: K.fg, objectName: A(5, "float") });
    txt(s, [
      { text: "Índice 88 → faixa Crítico → intervenção imediata.", options: { bold: true, color: K.fg, breakLine: true } },
      { text: "Por quê: vibração e temperatura acima do normal dos motores e 111 falhas no histórico.", options: {} },
    ], { x: 0.9, y: 5.1, w: 5.4, h: 1.4, fontSize: 14, paraSpaceAfter: 6, objectName: A(5, "float") });

    // exemplo 2: prioridade = índice + criticidade
    card(s, 6.8, 4.1, 5.9, 2.6, 6);
    await selo(s, 7.1, 4.35, 0.55, "FiList", K.accent, 6, "float");
    txt(s, "Prioridade = índice + criticidade", { x: 7.8, y: 4.42, w: 4.8, h: 0.4, fontSize: 19, bold: true, color: K.fg, objectName: A(6, "float") });
    const cell = (t, o = {}) => ({ text: t, options: Object.assign({ fontFace: FONT, fontSize: 13, color: K.fg2, fill: { color: K.surface2 }, align: "center", valign: "middle" }, o) });
    s.addTable([
      ["Equip.", "Índice", "Criticidade", "Prioridade"].map(h => cell(h, { bold: true, color: K.fg, fill: { color: K.line } })),
      [cell("M-201", { bold: true, color: "FFFFFF", fill: { color: K.accentDeep } }), cell("88", { fill: { color: K.accentDeep }, color: "FFFFFF" }), cell("Alta +30", { fill: { color: K.accentDeep }, color: "FFFFFF" }), cell("118 → 1º", { bold: true, color: "FFFFFF", fill: { color: K.accentDeep } })],
      [cell("AG-401", { bold: true }), cell("90"), cell("Média +15"), cell("105 → 2º")],
    ], { x: 7.1, y: 5.0, w: 5.3, colW: [1.15, 1.0, 1.55, 1.6], rowH: 0.36, border: { type: "solid", color: K.bg, pt: 1 }, objectName: A(7, "float") });
    txt(s, "O AG-401 tem índice maior, mas o M-201 é mais crítico para a planta e vem antes.", { x: 7.1, y: 6.15, w: 5.4, h: 0.45, fontSize: 12, color: K.muted, objectName: A(7) });
  }

  // ===== 5 — Índice de risco =====
  {
    const s = slide("O índice ordena bem quem tende a falhar", "Índice de risco · validação",
      "No teste, a taxa real de falha sobe a cada faixa. Reforçar: o índice ordena quem olhar primeiro, não é a probabilidade de falha.");
    const faixas = [["Normal", K.normal, 2.7], ["Atenção", K.atencao, 6.8], ["Alto risco", K.alto, 12.8], ["Crítico", K.critico, 26.8]];
    card(s, 0.6, 1.8, 7.5, 4.8, 1, { ef: "fade" });
    s.addChart(pres.charts.BAR, [{ name: "Falharam de verdade (%)", labels: faixas.map(f => f[0]), values: faixas.map(f => f[2]) }], {
      x: 0.8, y: 1.95, w: 7.1, h: 4.5, barDir: "col", barGapWidthPct: 55, objectName: A(2, "chart"),
      chartColors: faixas.map(f => f[1]), varyColors: true,
      showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: '0.0"%"', dataLabelColor: K.fg, dataLabelFontSize: 14, dataLabelFontFace: FONT, dataLabelFontBold: true,
      catAxisLabelColor: K.fg2, catAxisLabelFontSize: 14, catAxisLabelFontFace: FONT,
      valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" },
      catAxisLineShow: false, showLegend: false,
      showTitle: true, title: "Taxa real de falha por faixa (teste, 1.400 registros)", titleColor: K.fg2, titleFontSize: 14, titleFontFace: FONT,
    });
    card(s, 8.5, 1.8, 4.2, 4.8, 3, { fill: "1E1518", line: "4A2228" });
    await selo(s, 8.9, 2.15, 0.62, "FiTrendingUp", K.critico, 3, "float");
    txt(s, "~10×", { x: 8.9, y: 2.85, w: 3.5, h: 1.05, fontSize: 68, bold: true, color: K.critico, objectName: A(4, "zoom", "glow") });
    txt(s, "Equipamentos em Crítico falharam cerca de 10 vezes mais que os em Normal.", { x: 8.9, y: 3.95, w: 3.5, h: 0.9, fontSize: 16, color: K.fg, objectName: A(4) });
    s.addShape(pres.shapes.LINE, { x: 8.9, y: 5.0, w: 3.45, h: 0, objectName: A(5), line: { color: "4A2228", width: 1 } });
    txt(s, "Índice não é probabilidade: índice 80 não significa 80% de chance de falha.", { x: 8.9, y: 5.15, w: 3.5, h: 1.1, fontSize: 14, objectName: A(5) });
  }

  // ===== 8 — Resultados =====
  {
    const s = slide("Random Forest vence o baseline: 83% × 8%", "Resultados no teste",
      "O baseline (palpite) antecipa só 8 de cada 100 falhas; a Random Forest antecipa 83, cerca de 10 vezes mais. De cada 100 falhas reais, o modelo antecipa 83. O custo é ter alarmes falsos: cerca de 1 em cada 5 alertas vira falha de fato.");
    const bw = 3.15;
    // recall
    card(s, 0.6, 1.8, 3.8, 2.05, 1);
    txt(s, "83%", { x: 0.9, y: 1.95, w: 2.5, h: 0.85, fontSize: 46, bold: true, color: K.normal, objectName: A(1, "float") });
    txt(s, "das falhas reais antecipadas (recall)", { x: 0.9, y: 2.8, w: bw, h: 0.35, fontSize: 14, objectName: A(1, "float") });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.9, y: 3.3, w: bw, h: 0.14, rectRadius: 0.07, objectName: A(1, "float"), fill: { color: K.line }, line: { color: K.line, width: 0 } });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.9, y: 3.3, w: bw * 0.832, h: 0.14, rectRadius: 0.07, objectName: A(2, "wipe", "glow"), fill: { color: K.normal }, line: { color: K.normal, width: 0 } });
    // onde fica o baseline na mesma barra
    s.addShape(pres.shapes.LINE, { x: 0.9 + bw * 0.079, y: 3.2, w: 0, h: 0.34, objectName: A(2, "fade"), line: { color: K.fg, width: 2 } });
    txt(s, "baseline 7,9%", { x: 0.9 + bw * 0.079 + 0.08, y: 3.5, w: 1.5, h: 0.25, fontSize: 11, color: K.fg2, objectName: A(2, "fade") });
    // ROC-AUC
    card(s, 4.7, 1.8, 3.8, 2.05, 3);
    txt(s, "0,71", { x: 5.0, y: 1.95, w: 2.5, h: 0.85, fontSize: 46, bold: true, color: K.accent, objectName: A(3, "float") });
    txt(s, "ROC-AUC (teto da base: 0,72)", { x: 5.0, y: 2.8, w: bw, h: 0.35, fontSize: 14, objectName: A(3, "float") });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 5.0, y: 3.3, w: bw, h: 0.14, rectRadius: 0.07, objectName: A(3, "float"), fill: { color: K.line }, line: { color: K.line, width: 0 } });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 5.0, y: 3.3, w: bw * 0.71, h: 0.14, rectRadius: 0.07, objectName: A(4, "wipe", "glow"), fill: { color: K.accent }, line: { color: K.accent, width: 0 } });
    s.addShape(pres.shapes.LINE, { x: 5.0 + bw * 0.72, y: 3.2, w: 0, h: 0.34, objectName: A(4, "fade"), line: { color: K.fg, width: 2 } });
    // precision: 1 em 5 alertas
    card(s, 8.8, 1.8, 3.9, 2.05, 5);
    txt(s, "1 em 5", { x: 9.1, y: 1.95, w: 2.6, h: 0.85, fontSize: 46, bold: true, color: K.atencao, objectName: A(5, "float") });
    txt(s, "alertas vira falha de fato (precision 20%)", { x: 9.1, y: 2.8, w: 3.5, h: 0.35, fontSize: 14, objectName: A(5, "float") });
    for (let i = 0; i < 5; i++) s.addImage({ data: await icone("FiBell", i === 0 ? K.atencao : "3A4A66"), x: 9.1 + i * 0.42, y: 3.22, w: 0.3, h: 0.3, objectName: A(6, "zoom") });

    const hdr = ["Modelo", "Recall", "Precision", "ROC-AUC", "PR-AUC", "Falhas não detectadas", "Alarmes falsos"];
    const rows = [
      ["Baseline (palpite)", "7,9%", "15,5%", "0,50", "0,15", "186", "87"],
      ["Random Forest (em uso)", "83,2%", "20,2%", "0,71", "0,26", "34", "665"],
      ["XGBoost", "57,9%", "22,6%", "0,65", "0,23", "85", "400"],
    ];
    const cell = (t, o = {}) => ({ text: t, options: Object.assign({ fontFace: FONT, fontSize: 14, color: K.fg2, fill: { color: K.surface }, align: "center", valign: "middle" }, o) });
    const data = [
      hdr.map((h, i) => cell(h, { bold: true, color: K.fg, fill: { color: K.line }, align: i ? "center" : "left" })),
      ...rows.map((r, ri) => r.map((v, i) => cell(v, Object.assign({ align: i ? "center" : "left" }, ri === 1 ? { bold: true, color: "FFFFFF", fill: { color: K.accentDeep } } : {})))),
    ];
    s.addTable(data, { x: 0.6, y: 4.2, w: 12.1, colW: [3.1, 1.2, 1.4, 1.3, 1.2, 2.2, 1.7], rowH: 0.42, border: { type: "solid", color: K.bg, pt: 1 }, objectName: A(7, "float") });
    txt(s, "Teste com os 1.400 registros mais recentes, em dados sintéticos. Alerta = índice a partir de 60.", { x: 0.6, y: 6.1, w: 12, h: 0.4, fontSize: 13, color: K.muted, objectName: A(7) });
  }

  // ===== Painel: print em tela cheia (as explicações vêm no slide seguinte) =====
  telaCheia("tela_visao_geral.png", "Tela Visão geral do SIPREV",
    "Primeiro a tela como ela é: deixar a turma olhar por alguns segundos. Explicar MTBF e MTTR nos cards do topo. MTBF (tempo médio entre falhas) = horas em operação ÷ nº de falhas; quanto maior, melhor. Ex.: 1.000 h rodando com 4 falhas = 250 h. Na planta: 519 h. MTTR (tempo médio de reparo) = horas paradas ÷ nº de falhas; quanto menor, melhor. Ex.: 20 h parado em 4 falhas = 5 h. Na planta: 9,2 h. Exemplo real: o M-201 falha a cada 233 h (cerca de 10 dias) e fica 11,6 h parado; o V-502 roda 3.192 h entre falhas e volta em 3,8 h.");

  // ===== 9 — Painel: visão geral =====
  {
    const s = slide("Painel: onde agir primeiro, num só olhar", "Painel web · explicação",
      "A Visão geral responde em segundos: como está a planta, quem atacar primeiro e onde ficam os problemas.");
    const j = janela(s, "visao_geral.png", 0.6, 1.75, 7.7, 1);
    const pontos = [[0.185, 0.21], [0.185, 0.49], [0.314, 0.72], [0.177, 0.736]]; // regiões no print (fração da imagem)
    const itens = [
      ["5 indicadores da planta", "MTBF, MTTR, disponibilidade, paradas e custos"],
      ["Onde agir primeiro", "os 3 primeiros da fila de prioridade"],
      ["Quadro da planta", "equipamentos por área, com a cor do status"],
      ["Cor só para status", "fundo neutro e o status sempre escrito ao lado"],
    ];
    itens.forEach(([t, d], i) => {
      const g = i + 2, b = 0.36;
      numeroCirculo(s, i + 1, j.ix + pontos[i][0] * j.iw - b / 2, j.iy + pontos[i][1] * j.ih - b / 2, b, g);
      const y = 1.85 + i * 1.2;
      numeroCirculo(s, i + 1, 8.75, y, 0.44, g, "float");
      txt(s, t, { x: 9.35, y: y + 0.02, w: 3.4, h: 0.4, fontSize: 18, bold: true, color: K.fg, objectName: A(g, "float") });
      txt(s, d, { x: 9.35, y: y + 0.45, w: 3.4, h: 0.6, fontSize: 14, objectName: A(g, "float") });
    });
  }

  // ===== Assistente: print em tela cheia =====
  telaCheia("tela_assistente.png", "Tela Assistente de manutenção do SIPREV",
    "A tela do assistente como ela é. No próximo slide, os dois modos (local e IA) e exemplos de perguntas.");

  // ===== 12 — Assistente =====
  {
    const s = slide("Assistente: pergunte em português", "Assistente de manutenção",
      "O assistente funciona offline por padrão e usa IA quando há chave configurada. Em qualquer modo, os números vêm dos dados do sistema.");
    janela(s, "assistente.png", 0.6, 1.75, 6.4, 1);
    const modos = [["FiWifiOff", "Modo local", "Padrão. Offline e sem custo; os dados não saem do computador."], ["FiZap", "Modo IA (Groq)", "Opcional. Entende perguntas livres; se falhar, volta ao local."]];
    for (const [i, [ic, t, d]] of modos.entries()) {
      const x = 7.4 + i * 2.72, g = 2 + i;
      card(s, x, 1.75, 2.6, 1.95, g);
      await selo(s, x + 0.25, 1.95, 0.48, ic, K.accent, g, "float");
      txt(s, t, { x: x + 0.85, y: 2.0, w: 1.7, h: 0.4, fontSize: 16, bold: true, color: K.fg, objectName: A(g, "float") });
      txt(s, d, { x: x + 0.25, y: 2.6, w: 2.2, h: 1.0, fontSize: 13, objectName: A(g, "float") });
    }
    await selo(s, 7.4, 3.95, 0.48, "FiShield", K.normal, 4);
    txt(s, "Nenhum número é inventado: toda resposta vem dos dados do sistema.", { x: 8.0, y: 3.9, w: 4.7, h: 0.6, fontSize: 15, bold: true, color: K.fg, valign: "middle", objectName: A(4) });
    const perguntas = ["Qual o risco do M-201 e por quê?", "Compare P-101 e P-102", "Monte o plano de manutenção"];
    perguntas.forEach((q, i) => {
      const w = 0.6 + q.length * 0.105, x = 12.73 - w, y = 4.75 + i * 0.62, g = 5 + i;
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 0.46, rectRadius: 0.2, objectName: A(g, "float"), fill: { color: K.accentDeep }, line: { color: K.accent, width: 1 } });
      txt(s, q, { x, y, w, h: 0.46, fontSize: 14, color: "FFFFFF", align: "center", valign: "middle", objectName: A(g, "float") });
    });
  }

  // ===== 14 — Limitações e próximos passos =====
  {
    const s = slide("Limitações e próximos passos", "Roadmap",
      "Ser transparente sobre o limite: dados sintéticos. O próximo passo é trocar pela base real e reduzir os alarmes falsos.");
    card(s, 0.6, 1.85, 4.6, 4.65, 1, { fill: "1F1A12", line: "4A3A12" });
    await selo(s, 0.95, 2.2, 0.62, "FiAlertTriangle", K.atencao, 1, "float");
    txt(s, "Dados sintéticos", { x: 1.75, y: 2.3, w: 3.3, h: 0.45, fontSize: 20, bold: true, color: K.fg, objectName: A(1, "float") });
    txt(s, "Os números mostram que o sistema funciona de ponta a ponta, não o desempenho em equipamentos reais. Com dados reais, tudo é recalculado.", { x: 0.95, y: 3.05, w: 3.95, h: 1.6, fontSize: 15, objectName: A(1, "float") });
    s.addShape(pres.shapes.LINE, { x: 0.95, y: 4.85, w: 3.9, h: 0, objectName: A(1, "float"), line: { color: "4A3A12", width: 1 } });
    txt(s, "Alarmes falsos: cerca de 4 em cada 5 alertas ainda não viram falha.", { x: 0.95, y: 5.05, w: 3.95, h: 1.0, fontSize: 15, color: K.fg, objectName: A(1, "float") });

    const prox = [
      ["Dados reais do SAP PM", "trocar a base sintética e retreinar o modelo"],
      ["Menos alarmes falsos", "ajustar o ponto de corte pelo custo real de cada erro"],
      ["Explicação de cada alerta", "SHAP por equipamento"],
      ["Uso na planta", "PostgreSQL, login, avaliação dos alertas e Power BI conectado"],
      ["Horizonte de previsão", "risco para 7, 15 e 30 dias e API"],
    ];
    const lx = 5.95, y0 = 2.05, step = 0.92;
    s.addShape(pres.shapes.LINE, { x: lx, y: y0, w: 0, h: step * 4, objectName: A(2, "wipeD"), line: { color: K.line, width: 2.5 } });
    prox.forEach(([t, d], i) => {
      const y = y0 + i * step, g = 3 + i;
      numeroCirculo(s, i + 1, lx - 0.22, y - 0.22, 0.44, g);
      txt(s, t, { x: 6.45, y: y - 0.24, w: 6.2, h: 0.4, fontSize: 18, bold: true, color: K.fg, objectName: A(g, "float") });
      txt(s, d, { x: 6.45, y: y + 0.14, w: 6.2, h: 0.4, fontSize: 14, objectName: A(g, "float") });
    });
  }

  // ===== 15 — Encerramento =====
  {
    const s = pres.addSlide({ masterName: "Destaque" });
    s.addNotes("Fechar com a ideia central e abrir para perguntas.");
    txt(s, "Prever a falha para\nplanejar a manutenção", { x: 0.8, y: 0.9, w: 11.7, h: 1.9, fontSize: 48, bold: true, color: K.fg, objectName: A(1, "float", "gradtext") });
    const pilares = [["FiActivity", "Risco explicável"], ["FiList", "Fila única de prioridade"], ["FiBarChart2", "Indicadores confiáveis"], ["FiMessageSquare", "Assistente com dados reais"]];
    for (const [i, [ic, t]] of pilares.entries()) {
      const x = 0.8 + i * 2.95, g = 2 + i;
      card(s, x, 3.25, 2.75, 1.0, g, { fill: K.surface });
      await selo(s, x + 0.2, 3.47, 0.56, ic, K.accent, g, "float");
      txt(s, t, { x: x + 0.9, y: 3.25, w: 1.75, h: 1.0, fontSize: 15, bold: true, color: K.fg, valign: "middle", objectName: A(g, "float") });
    }
    barrasStatus(s, 0.8, 4.8, 6);
    txt(s, "Obrigado!", { x: 0.8, y: 5.15, w: 8, h: 0.7, fontSize: 32, bold: true, color: K.accent, objectName: A(7, "zoom") });
  }

  await pres.writeFile({ fileName: OUT });
  console.log("ok:", OUT);
})().catch(e => { console.error(e); process.exit(1); });
