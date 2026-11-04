// cvi-amr-analysis charts.js
(function() {
  var style = getComputedStyle(document.documentElement);
  var accent = style.getPropertyValue('--accent').trim();
  var accent2 = style.getPropertyValue('--accent2').trim();
  var accent3 = style.getPropertyValue('--accent3').trim();
  var ink = style.getPropertyValue('--ink').trim();
  var muted = style.getPropertyValue('--muted').trim();
  var rule = style.getPropertyValue('--rule').trim();
  var bg2 = style.getPropertyValue('--bg2').trim();
  var danger = style.getPropertyValue('--danger').trim();
  var warn = style.getPropertyValue('--warn').trim();

  // --- Chart 1: File Type Distribution (Pie) ---
  var chart1 = echarts.init(document.getElementById('chart-filetype'), null, { renderer: 'svg' });
  chart1.setOption({
    animation: false,
    tooltip: {
      trigger: 'item',
      appendToBody: true,
      formatter: '{b}: {c} KB ({d}%)',
      backgroundColor: bg2,
      borderColor: rule,
      textStyle: { color: ink }
    },
    legend: {
      orient: 'vertical',
      right: '5%',
      top: 'center',
      textStyle: { color: muted, fontSize: 12 },
      itemWidth: 14,
      itemHeight: 14
    },
    series: [{
      type: 'pie',
      radius: ['40%', '70%'],
      center: ['38%', '50%'],
      avoidLabelOverlap: true,
      itemStyle: {
        borderColor: bg2,
        borderWidth: 2
      },
      label: {
        show: true,
        color: ink,
        fontSize: 11,
        formatter: '{b}\n{d}%'
      },
      labelLine: {
        lineStyle: { color: rule }
      },
      data: [
        { value: 2220, name: 'libjsapi_bridge.so (原生库)', itemStyle: { color: danger } },
        { value: 835, name: 'apps_*.js.bin (应用模块)', itemStyle: { color: accent } },
        { value: 615, name: 'tools_*.js.bin (系统工具)', itemStyle: { color: accent2 } },
        { value: 357, name: 'game_*.js.bin (游戏)', itemStyle: { color: accent3 } },
        { value: 193, name: '其他 .js.bin (框架)', itemStyle: { color: warn } },
        { value: 2460, name: 'images/ (图片资源)', itemStyle: { color: muted } }
      ]
    }]
  });
  window.addEventListener('resize', function() { chart1.resize(); });

  // --- Chart 2: App Module Sizes (Horizontal Bar) ---
  var chart2 = echarts.init(document.getElementById('chart-apps'), null, { renderer: 'svg' });
  var appData = [
    { name: 'apps_qqbot', size: 74.5 },
    { name: 'apps_bilis', size: 71.7 },
    { name: 'apps_assis', size: 53.5 },
    { name: 'apps_chaty', size: 52.9 },
    { name: 'apps_chats', size: 45.4 },
    { name: 'apps_music', size: 45.1 },
    { name: 'apps_wyyyy', size: 41.2 },
    { name: 'apps_fanqie', size: 36.4 },
    { name: 'apps_comic', size: 35.7 },
    { name: 'apps_shop', size: 30.3 },
    { name: 'apps_onion', size: 26.6 },
    { name: 'apps_browser', size: 23.5 },
    { name: 'apps_games', size: 19.6 },
    { name: 'apps_webui', size: 15.0 },
    { name: 'apps_iwara', size: 12.5 },
    { name: 'apps_xvids', size: 9.3 }
  ];
  appData.sort(function(a, b) { return a.size - b.size; });
  chart2.setOption({
    animation: false,
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      appendToBody: true,
      formatter: function(params) {
        return params[0].name + ': ' + params[0].value + ' KB';
      },
      backgroundColor: bg2,
      borderColor: rule,
      textStyle: { color: ink }
    },
    grid: {
      left: '3%',
      right: '8%',
      bottom: '3%',
      top: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'value',
      name: '大小 (KB)',
      nameTextStyle: { color: muted, fontSize: 11 },
      axisLabel: { color: muted, fontSize: 11 },
      axisLine: { lineStyle: { color: rule } },
      splitLine: { lineStyle: { color: rule, opacity: 0.3 } }
    },
    yAxis: {
      type: 'category',
      data: appData.map(function(d) { return d.name; }),
      axisLabel: {
        color: ink,
        fontSize: 11,
        fontFamily: 'monospace'
      },
      axisLine: { lineStyle: { color: rule } },
      axisTick: { show: false }
    },
    series: [{
      type: 'bar',
      data: appData.map(function(d) {
        var color = accent;
        if (d.name === 'apps_qqbot' || d.name === 'apps_bilis' || d.name === 'apps_onion' || d.name === 'apps_webui') color = accent2;
        if (d.name === 'apps_music' || d.name === 'apps_games' || d.name === 'apps_comic' || d.name === 'apps_fanqie') color = accent3;
        return { value: d.size, itemStyle: { color: color, borderRadius: [0, 3, 3, 0] } };
      }),
      barWidth: '60%',
      label: {
        show: true,
        position: 'right',
        color: muted,
        fontSize: 10,
        formatter: '{c} KB'
      }
    }]
  });
  window.addEventListener('resize', function() { chart2.resize(); });

  // --- Mermaid Init ---
  if (typeof mermaid !== 'undefined') {
    mermaid.initialize({
      startOnLoad: true,
      theme: 'dark',
      themeVariables: {
        primaryColor: bg2,
        primaryTextColor: ink,
        primaryBorderColor: accent,
        lineColor: rule,
        secondaryColor: bg2,
        tertiaryColor: bg2,
        fontFamily: 'inherit'
      },
      securityLevel: 'loose',
      flowchart: {
        useMaxWidth: true,
        htmlLabels: true,
        curve: 'basis'
      }
    });
  }
})();
