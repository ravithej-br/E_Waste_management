import React from 'react';
import { Cpu, Database, MapPin, ShieldCheck, Lock } from 'lucide-react';

export default function AboutPage() {
  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-10">
      <div className="rounded-3xl bg-forest-900 text-white p-8 sm:p-10 shadow-lg">
        <p className="text-xs font-semibold uppercase tracking-wider text-emerald-300">B.E. Computer Science Mini-Project</p>
        <h1 className="text-2xl sm:text-4xl font-extrabold mt-2">
          Smart E-Waste Management System Using AI-Based Classification, Location-Based Recycling & Role-Based Collection
        </h1>
        <p className="text-slate-200 mt-4 text-sm sm:text-base leading-relaxed">
          India generates millions of tonnes of electronic waste annually, yet informal dismantling leads to toxic
          heavy metal contamination (lead, mercury, cadmium, lithium). EcoScan bridges citizens, authorized recyclers,
          and administrators into one transparent, safety-first platform.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="rounded-2xl bg-white border border-slate-200 p-6 space-y-3">
          <div className="flex items-center gap-2 text-emerald-700 font-bold">
            <Cpu className="w-5 h-5" />
            <h2>AI Classification & Calibration</h2>
          </div>
          <p className="text-sm text-slate-600 leading-relaxed">
            Uses a trained EfficientNet-B0 classifier exported to ONNX Runtime for low-latency CPU inference across
            7 classes (battery, cfl_bulb, keyboard, mobile_phone, monitor_crt, pcb, other). Post-hoc temperature scaling
            (T = 0.4923) calibrates probability outputs, and a 65% threshold triggers manual selection prompts when an image is ambiguous.
          </p>
        </div>

        <div className="rounded-2xl bg-white border border-slate-200 p-6 space-y-3">
          <div className="flex items-center gap-2 text-emerald-700 font-bold">
            <MapPin className="w-5 h-5" />
            <h2>GIS & Responsible Geocoding</h2>
          </div>
          <p className="text-sm text-slate-600 leading-relaxed">
            Combines Browser Geolocation API, Leaflet + OpenStreetMap tiles, Haversine distance ranking against
            verified database organization coordinates, offline Bengaluru PIN lookup, rate-limited OpenStreetMap Nominatim
            geocoding, and Google Maps directions links.
          </p>
        </div>

        <div className="rounded-2xl bg-white border border-slate-200 p-6 space-y-3">
          <div className="flex items-center gap-2 text-emerald-700 font-bold">
            <Lock className="w-5 h-5" />
            <h2>Security & Privacy Design</h2>
          </div>
          <p className="text-sm text-slate-600 leading-relaxed">
            Enforces JWT authentication, bcrypt password hashing, and strict backend RBAC. Street addresses and phone
            numbers on open pickup requests stay masked until accepted by the authorized organization, and uploaded
            images have EXIF GPS metadata stripped.
          </p>
        </div>

        <div className="rounded-2xl bg-white border border-slate-200 p-6 space-y-3">
          <div className="flex items-center gap-2 text-emerald-700 font-bold">
            <Database className="w-5 h-5" />
            <h2>Impact Estimation Methodology</h2>
          </div>
          <p className="text-sm text-slate-600 leading-relaxed">
            Dashboard environmental impact numbers are clearly labelled estimates computed from completed (RECYCLED)
            pickups using user-entered approximate weight (kg) or category unit-weight benchmarks multiplied by
            documented category CO2e recovery factors.
          </p>
        </div>
      </div>

      <div className="rounded-2xl bg-emerald-50 border border-emerald-200 p-6 flex items-start gap-3">
        <ShieldCheck className="w-6 h-6 text-emerald-700 shrink-0 mt-0.5" />
        <div className="text-sm text-emerald-950">
          <p className="font-bold">Academic Demonstration Notice</p>
          <p className="mt-1">
            Sample organizations seeded for demonstration are explicitly marked with the &ldquo;Demo Sample&rdquo; badge and
            <code> [DEMO SAMPLE] </code> prefix. Unverified organizations cannot accept pickup requests until verified by an Administrator.
          </p>
        </div>
      </div>
    </div>
  );
}
