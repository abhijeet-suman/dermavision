import React, { useEffect, useState } from 'react';
import {
  ExternalLink,
  Globe,
  Loader2,
  MapPin,
  Navigation,
  Phone,
  Search,
  Stethoscope,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { fetchNearbyDoctors } from '../services/backendApi';
import { FacilityItem } from '../types/dermavision';

export const FindDoctors: React.FC = () => {
  const { user } = useApp();

  const defaultQuery = [
    user?.profile.locality,
    user?.profile.city,
    user?.profile.state,
    user?.profile.pin_code,
  ]
    .filter(Boolean)
    .join(', ');

  const [query, setQuery] = useState(defaultQuery);
  const [typeFilter, setTypeFilter] = useState<string>('All');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [provider, setProvider] = useState<string>('');
  const [searchCenterLabel, setSearchCenterLabel] = useState<string>('');
  const [facilities, setFacilities] = useState<FacilityItem[]>([]);
  const [hasSearched, setHasSearched] = useState(false);

  const runSearch = async (params: { lat?: number; lon?: number; query?: string }) => {
    setLoading(true);
    setError(null);
    setHasSearched(true);
    setFacilities([]);
    setProvider('');
    setSearchCenterLabel('');
    try {
      const data = await fetchNearbyDoctors({
        ...params,
        radius_meters: 12000,
      });
      setFacilities(data.facilities);
      setProvider(data.provider);
      setSearchCenterLabel(data.search_center.label);
    } catch (err) {
      setFacilities([]);
      setProvider('');
      setSearchCenterLabel('');
      setError(err instanceof Error ? err.message : 'Unable to fetch nearby clinics.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (defaultQuery) {
      runSearch({ query: defaultQuery });
    }
  }, []);

  const handleUseGps = () => {
    if (!navigator.geolocation) {
      setError('Browser geolocation is unavailable. Please search manually by city or PIN code.');
      return;
    }
    setLoading(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => runSearch({ lat: pos.coords.latitude, lon: pos.coords.longitude }),
      (geoErr) => {
        setLoading(false);
        setError(`Location permission denied (${geoErr.message}). Use manual search instead.`);
      },
      { timeout: 10000 }
    );
  };

  const facilityTypes = [
    'All',
    'Dermatology Clinic',
    'Hospital',
    'General Physician / Clinic',
    'Wound Care Clinic',
  ];

  const filtered =
    typeFilter === 'All'
      ? facilities
      : facilities.filter((f) => f.facility_type === typeFilter);

  return (
    <div className="space-y-6">
      <section className="dv-card p-6 space-y-4">
        <div>
          <h2 className="text-base font-semibold text-charcoal-900">
            Find Nearby Dermatologists, Physicians & Hospitals
          </h2>
          <p className="text-xs text-charcoal-500 mt-1">
            Initialized using your saved area, city, and PIN code. All results come live from{' '}
            {provider || 'verified maps services'} — never fabricated clinics or doctors.
          </p>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (query.trim()) runSearch({ query: query.trim() });
          }}
          className="flex flex-col sm:flex-row gap-3"
        >
          <div className="relative flex-1">
            <Search className="h-4 w-4 text-charcoal-400 absolute left-3.5 top-3" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Area, city, state, or PIN code..."
              className="dv-input pl-10"
            />
          </div>
          <button type="submit" disabled={loading || !query.trim()} className="dv-btn-primary">
            <Search className="h-4 w-4" /> Search
          </button>
          <button type="button" disabled={loading} onClick={handleUseGps} className="dv-btn-secondary">
            <Navigation className="h-4 w-4" /> Use My Location
          </button>
        </form>

        {searchCenterLabel && (
          <p className="text-xs text-charcoal-500">
            Searching near: <strong className="text-charcoal-800">{searchCenterLabel}</strong>
          </p>
        )}

        <div className="flex flex-wrap gap-2">
          {facilityTypes.map((ft) => (
            <button
              key={ft}
              type="button"
              onClick={() => setTypeFilter(ft)}
              className={`rounded-full px-3 py-1 text-xs font-medium border ${
                typeFilter === ft
                  ? 'bg-tealcare-500 text-white border-tealcare-500'
                  : 'bg-warm-50 text-charcoal-700 border-warm-200'
              }`}
            >
              {ft}
            </button>
          ))}
        </div>
      </section>

      {loading && (
        <div className="dv-card p-12 text-center space-y-2">
          <Loader2 className="h-8 w-8 text-tealcare-600 animate-spin mx-auto" />
          <p className="text-xs text-charcoal-600">Searching nearby clinics and hospitals...</p>
        </div>
      )}

      {!loading && error && (
        <div className="dv-card p-5 border-red-200 bg-red-50/60 text-xs text-red-900 space-y-3">
          <div>
            <p className="font-semibold">Directory Lookup Notice</p>
            <p className="mt-1">{error}</p>
          </div>
          {query.trim() && (
            <button
              type="button"
              onClick={() => runSearch({ query: query.trim() })}
              className="dv-btn-secondary text-xs"
            >
              Retry Search
            </button>
          )}
        </div>
      )}

      {!loading && hasSearched && !error && filtered.length === 0 && (
        <div className="dv-card p-10 text-center space-y-2">
          <Stethoscope className="h-8 w-8 text-charcoal-400 mx-auto" />
          <p className="text-sm font-medium text-charcoal-800">
            {provider === 'unavailable'
              ? 'Live facility directory is temporarily unavailable. Please try again shortly.'
              : 'No matching facilities returned for this filter in the area'}
          </p>
          <p className="text-xs text-charcoal-500">
            Try switching the filter to All or searching a broader city name.
          </p>
        </div>
      )}

      {!loading && filtered.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {filtered.map((item) => {
            const hasCoords =
              typeof item.lat === 'number' &&
              Number.isFinite(item.lat) &&
              item.lat >= -90 &&
              item.lat <= 90 &&
              typeof item.lon === 'number' &&
              Number.isFinite(item.lon) &&
              item.lon >= -180 &&
              item.lon <= 180;
            const directionsUrl = hasCoords
              ? `https://www.google.com/maps/dir/?api=1&destination=${item.lat},${item.lon}`
              : null;
            return (
              <article key={item.external_id} className="dv-card p-5 flex flex-col justify-between gap-4">
                <div className="space-y-2">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="inline-block rounded-full bg-tealcare-50 border border-tealcare-200 px-2.5 py-0.5 text-[11px] font-medium text-tealcare-700">
                        {item.specialisation}
                      </span>
                      <h3 className="mt-1.5 text-base font-semibold text-charcoal-900">
                        {item.name}
                      </h3>
                    </div>
                    <span className="rounded-xl bg-sage-50 border border-sage-200 px-2.5 py-1 text-xs font-semibold text-sage-700 tabular-nums shrink-0">
                      {item.distance_km.toFixed(1)} km
                    </span>
                  </div>

                  <p className="text-xs text-charcoal-600 flex items-start gap-1.5">
                    <MapPin className="h-3.5 w-3.5 text-charcoal-400 shrink-0 mt-0.5" />
                    <span>{item.address}</span>
                  </p>

                  {item.phone && (
                    <p className="text-xs text-charcoal-700 flex items-center gap-1.5">
                      <Phone className="h-3.5 w-3.5 text-charcoal-400 shrink-0" />
                      <span>{item.phone}</span>
                    </p>
                  )}
                </div>

                <div className="flex flex-wrap items-center justify-between gap-2 pt-3 border-t border-warm-200 text-xs">
                  {item.website ? (
                    <a
                      href={item.website}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-charcoal-600 hover:underline"
                    >
                      <Globe className="h-3.5 w-3.5" /> Website
                    </a>
                  ) : (
                    <span className="text-charcoal-400">{item.source}</span>
                  )}

                  {directionsUrl && (
                    <a
                      href={directionsUrl}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1.5 font-semibold text-tealcare-700 hover:underline"
                    >
                      Directions <ExternalLink className="h-3.5 w-3.5" />
                    </a>
                  )}
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
};
