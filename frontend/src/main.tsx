import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { CircleMarker, MapContainer, Polyline, Popup, TileLayer } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import './style.css';

type Vehicle = { id: number; name: string; latitude: number; longitude: number; speed_kmh: number; recorded_at: string };
type Track = { features: { geometry: { coordinates: [number, number] } }[] };

function App() {
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [selected, setSelected] = useState<number | null>(null);
  const [track, setTrack] = useState<[number, number][]>([]);
  const [error, setError] = useState('');
  const [trackError, setTrackError] = useState('');
  const [updated, setUpdated] = useState<Date | null>(null);

  useEffect(() => {
    let active = true;
    let timer: ReturnType<typeof setTimeout>;
    const controller = new AbortController();
    async function refresh() {
      try {
        const response = await fetch('/api/vehicles', { signal: controller.signal });
        if (!response.ok) throw new Error(`API: ${response.status}`);
        const data: Vehicle[] = await response.json();
        if (active) { setVehicles(data); setError(''); setUpdated(new Date()); }
      } catch (e) { if (active) setError(e instanceof Error ? e.message : 'Ошибка загрузки'); }
      finally { if (active) timer = setTimeout(refresh, 5000); }
    }
    void refresh();
    return () => { active = false; controller.abort(); clearTimeout(timer); };
  }, []);

  useEffect(() => {
    setTrack([]); setTrackError('');
    if (selected === null) return;
    let active = true;
    let timer: ReturnType<typeof setTimeout>;
    const controller = new AbortController();
    async function refreshTrack() {
      try {
        const response = await fetch(`/api/vehicles/${selected}/track?limit=100`, { signal: controller.signal });
        if (!response.ok) throw new Error(`API: ${response.status}`);
        const data: Track = await response.json();
        if (active) { setTrack(data.features.map(f => [f.geometry.coordinates[1], f.geometry.coordinates[0]])); setTrackError(''); }
      } catch (e) { if (active) setTrackError(e instanceof Error ? e.message : 'Ошибка загрузки маршрута'); }
      finally { if (active) timer = setTimeout(refreshTrack, 5000); }
    }
    void refreshTrack();
    return () => { active = false; controller.abort(); clearTimeout(timer); };
  }, [selected]);

  return <div className="layout">
    <aside><div className="brand">GIS <span>DEMO</span></div><h1>Диспетчерская</h1>
      <p className="subtitle">Демонстрация телеметрии транспорта</p>
      <div className="stats"><strong>{vehicles.length}</strong><span>объектов на карте</span></div>
      <p className="status">{error ? `Ошибка обновления: ${error}` : updated ? `Обновлено в ${updated.toLocaleTimeString('ru-RU')}` : 'Ожидание данных…'}</p>
      {trackError && <p className="status">Ошибка маршрута: {trackError}</p>}
      <h2>Транспорт <small>Выберите для просмотра пути</small></h2>
      <div className="list">{vehicles.map(v => <button key={v.id} className={selected === v.id ? 'item selected' : 'item'} onClick={() => setSelected(v.id)}>
        <span><b>{v.name}</b><small>{new Date(v.recorded_at).toLocaleTimeString('ru-RU')}</small></span><strong>{v.speed_kmh.toFixed(1)} <small>км/ч</small></strong>
      </button>)}</div>
      <p className="foot">Данные сгенерированы для демонстрации</p>
    </aside>
    <section className="map"><MapContainer center={[55.765, 37.63]} zoom={12} className="leaflet-map">
      <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' url="https://tile.openstreetmap.org/{z}/{x}/{y}.png" />
      {vehicles.map(v => <CircleMarker key={v.id} center={[v.latitude, v.longitude]} radius={selected === v.id ? 9 : 7} pathOptions={{ color: '#fff', weight: 2, fillColor: selected === v.id ? '#f59e0b' : '#1769e0', fillOpacity: 1 }} eventHandlers={{ click: () => setSelected(v.id) }}><Popup><b>{v.name}</b><br />{v.speed_kmh.toFixed(1)} км/ч<br />{new Date(v.recorded_at).toLocaleString('ru-RU')}</Popup></CircleMarker>)}
      {track.length > 1 && <Polyline positions={track} pathOptions={{ color: '#f59e0b', weight: 4 }} />}
    </MapContainer></section>
  </div>;
}

createRoot(document.getElementById('root')!).render(<React.StrictMode><App /></React.StrictMode>);
