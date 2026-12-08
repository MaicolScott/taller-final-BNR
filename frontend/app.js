// Polling: el navegador pide al backend el panel del dispositivo cada 2 s.
const byId = id => document.getElementById(id);
const number = (value, digits = 2) => Number(value).toLocaleString("es-CL", {
    minimumFractionDigits: digits, maximumFractionDigits: digits
});
const localTime = (value, includeDate = false) => {
    const options = includeDate
        ? {month: "short", day: "numeric", hour:"2-digit", minute:"2-digit"}
        : {hour:"2-digit", minute:"2-digit", second:"2-digit"};
    return new Date(value).toLocaleString("es-CL", options);
};

function connection(message, state) {
    const item = byId("connection");
    item.className = "status " + state;
    item.lastChild.textContent = message;
}

function notice(message) {
    byId("notice").hidden = !message;
    byId("notice").textContent = message;
}

function rows(id, items, empty) {
    const tbody = byId(id);
    tbody.replaceChildren();
    if (!items.length) {
        const cell = tbody.insertRow().insertCell();
        cell.colSpan = 4;
        cell.textContent = empty;
        cell.className = "muted";
        return;
    }
    for (const item of items) {
        const row = tbody.insertRow();
        for (const value of item) row.insertCell().textContent = value;
    }
}

// SVG local: no requiere CDN ni bibliotecas externas.
function drawChart(history) {
    const svg = byId("chart");
    svg.replaceChildren();
    const add = (tag, attrs, content) => {
        const element = document.createElementNS("http://www.w3.org/2000/svg", tag);
        Object.entries(attrs).forEach(([key, value]) => element.setAttribute(key, value));
        if (content !== undefined) element.textContent = content;
        svg.appendChild(element);
        return element;
    };
    const points = [...history].reverse();
    const x0 = 50, x1 = 580, y0 = 18, y1 = 192;
    if (!points.length) {
        add("text", {x:300,y:113,"text-anchor":"middle",fill:"#617681","font-size":14}, "Esperando mediciones…");
        return;
    }
    const values = points.map(p => p.temperatura);
    const min = Math.floor(Math.min(...values) - 1);
    const max = Math.ceil(Math.max(...values) + 1);
    const x = i => points.length === 1 ? (x0+x1)/2 : x0 + i/(points.length-1)*(x1-x0);
    const y = value => y1 - (value-min)/(max-min)*(y1-y0);
    for (let i=0; i<=4; i++) {
        const tick = min+(max-min)*i/4, Y = y(tick);
        add("line",{x1:x0,x2:x1,y1:Y,y2:Y,stroke:"#e4eeeb","stroke-dasharray":"4 4"});
        add("text",{x:x0-8,y:Y+4,fill:"#617681","font-size":11,"text-anchor":"end"},number(tick,1));
    }
    const coords = points.map((p,i) => [x(i),y(p.temperatura)]);
    if (points.length > 1) {
        add("polygon", {points: [[x(0),y1],...coords,[x(points.length-1),y1]].map(p=>p.join(",")).join(" "),fill:"#dff4ed"});
        add("polyline",{points:coords.map(p=>p.join(",")).join(" "),fill:"none",stroke:"#087f72","stroke-width":3,"stroke-linecap":"round","stroke-linejoin":"round"});
    }
    points.forEach((p,i)=>{
        const circle = add("circle",{cx:x(i),cy:y(p.temperatura),r:4.5,fill:"#087f72",stroke:"white","stroke-width":1.5});
        const title = document.createElementNS("http://www.w3.org/2000/svg","title");
        title.textContent = localTime(p.fecha) + " · " + number(p.temperatura) + " °C";
        circle.appendChild(title);
        if (i===0 || i===points.length-1 || (points.length>3 && i===Math.floor((points.length-1)/2))) {
            add("text",{x:x(i),y:214,"text-anchor":points.length===1?"middle":i===0?"start":i===points.length-1?"end":"middle",fill:"#617681","font-size":11},localTime(p.fecha));
        }
    });
}

function render(data) {
    const current = data.actual;
    const trend = data.tendenciaTemperatura;
    byId("temperature").textContent = current ? number(current.temperatura) : "—";
    byId("humidity").textContent = current ? number(current.humedad) : "—";
    byId("water").textContent = current ? current.nivelAgua*25 : "—";
    byId("humidityBar").style.width = (current ? current.humedad : 0)+"%";
    byId("tankFill").style.height = (current ? current.nivelAgua*25 : 0)+"%";
    byId("waterText").textContent = current ? "Nivel "+current.nivelAgua+" de 4" : "Sin medición";
    byId("trend").textContent = trend === null ? "Sin medición anterior" :
        (trend > 0 ? "↑ +" : trend < 0 ? "↓ " : "→ ") + number(trend) + " °C respecto a la anterior";
    const stale = current && Date.now() - new Date(current.fecha).getTime() > 30000;
    connection(!current ? "Sin mediciones" : stale ? "Sensor sin señal" : "Recibiendo datos", current && !stale ? "live" : "bad");
    notice(!current ? "Esperando la primera medición. Inicia el simulador o envía datos desde el ESP32." :
        stale ? "Hace más de 30 segundos que no hay una medición nueva. Se muestran los últimos datos guardados." : "");
    const alerts = byId("alerts");
    alerts.replaceChildren();
    const messages = !current ? [{mensaje:"Sin datos para evaluar."}] :
        data.alertas.length ? data.alertas : [{mensaje:"✓ Temperatura y nivel de agua dentro de los umbrales."}];
    for (const alert of messages) {
        const div = document.createElement("div");
        div.className = !current ? "muted" : data.alertas.length ? "alert" : "alert ok";
        div.textContent = alert.mensaje;
        alerts.appendChild(div);
    }
    rows("history",data.historico.map(p=>[localTime(p.fecha),number(p.temperatura)+" °C",number(p.humedad)+" %",p.nivelAgua*25+" %"]),"Sin registros");
    rows("hourly",[...data.promediosPorHora].reverse().map(p=>[localTime(p.hora,true),number(p.temperaturaPromedio)+" °C",number(p.humedadPromedio)+" %",p.cantidad]),"Sin registros en las últimas 24 h");
    drawChart(data.historico);
    byId("meta").textContent = "Fuente: "+(data.fuente==="redis"?"Redis (caché)":"MongoDB")+" · Última lectura: "+(current?localTime(current.fecha,true):"—");
}

let selected = null;
let busy = false;

async function getJson(path) {
    const response = await fetch(path,{cache:"no-store",signal:AbortSignal.timeout(5000)});
    if (!response.ok) throw Error("HTTP "+response.status);
    return response.json();
}

async function poll() {
    if (busy) return;
    busy = true;
    try {
        const {devices} = await getJson("/api/devices");
        const select = byId("device");
        const available = devices.length ? devices : ["esp32_1"];
        if (!selected || !available.includes(selected)) selected = devices.includes("esp32_1") ? "esp32_1" : available[0];
        const existing = [...select.options].map(option => option.value);
        if (JSON.stringify(existing)!==JSON.stringify(available) || select.options[0].textContent!==available[0]) {
            select.replaceChildren(...available.map(id => new Option(id,id)));
        }
        select.value = selected;
        const target = selected;
        const data = await getJson("/api/dashboard?deviceId="+encodeURIComponent(target));
        if (target===selected) render(data);
    } catch (error) {
        connection("Sin conexión con API", "bad");
        notice("No pudimos actualizar el panel. Los valores visibles son los últimos recibidos. Reintentando…");
    } finally {
        busy = false;
    }
}

byId("device").addEventListener("change",event=>{
    selected=event.target.value;
    render({actual:null,historico:[],promediosPorHora:[],alertas:[],tendenciaTemperatura:null,fuente:"mongodb"});
    notice("Cargando el dispositivo seleccionado…");
    poll();
});
rows("history",[],"Sin registros");
rows("hourly",[],"Sin registros");
drawChart([]);
poll();
setInterval(poll,2000);
