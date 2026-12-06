import { useState, useCallback } from 'react';

export const DEFAULT_LOCATION = {
  lat: 12.9716,
  lon: 77.5946,
  label: 'Central Bengaluru (Default)',
  isDefault: true,
};

export function useGeolocation() {
  const [coords, setCoords] = useState(DEFAULT_LOCATION);
  const [locating, setLocating] = useState(false);
  const [permissionDenied, setPermissionDenied] = useState(false);
  const [geoError, setGeoError] = useState(null);

  const requestLocation = useCallback(() => {
    if (!navigator.geolocation) {
      setGeoError('Browser geolocation is not supported. Enter your address or PIN manually.');
      return;
    }
    setLocating(true);
    setGeoError(null);
    navigator.geolocation.getCurrentPosition(
      (position) => {
        setCoords({
          lat: Number(position.coords.latitude.toFixed(6)),
          lon: Number(position.coords.longitude.toFixed(6)),
          label: 'Your GPS Location',
          isDefault: false,
        });
        setPermissionDenied(false);
        setLocating(false);
      },
      (err) => {
        setLocating(false);
        if (err.code === err.PERMISSION_DENIED) {
          setPermissionDenied(true);
          setGeoError('Location permission denied. Enter an address, PIN code, or Bengaluru locality below.');
        } else {
          setGeoError('Unable to detect GPS coordinates automatically. Enter an address or select a locality.');
        }
      },
      { enableHighAccuracy: true, timeout: 8000, maximumAge: 60000 }
    );
  }, []);

  const setManualLocation = useCallback((lat, lon, label = 'Selected Location') => {
    setCoords({
      lat: Number(lat),
      lon: Number(lon),
      label,
      isDefault: false,
    });
    setGeoError(null);
  }, []);

  return {
    coords,
    locating,
    permissionDenied,
    geoError,
    requestLocation,
    setManualLocation,
  };
}
