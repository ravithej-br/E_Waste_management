import React from 'react';
import { Link } from 'react-router-dom';
import {
  Camera,
  MapPin,
  Truck,
  ShieldCheck,
  ArrowRight,
  Cpu,
  Leaf,
  Building2,
  CheckCircle2,
} from 'lucide-react';
import { useAuth, getDashboardPathForRole } from '../../context/AuthContext';

export default function LandingPage() {
  const { isAuthenticated, role } = useAuth();

  const features = [
    {
      icon: Camera,
      title: 'AI E-Waste Identification',
      desc: 'Snap or upload an electronic device photo. Our calibrated EfficientNet-B0 ONNX classifier identifies 7 e-waste categories in milliseconds.',
    },
    {
      icon: ShieldCheck,
      title: 'Safe Disposal Guidance',
      desc: 'Receive hazard ratings, toxic compound alerts, and handling precautions aligned with India E-Waste (Management) Rules 2022.',
    },
    {
      icon: MapPin,
      title: 'Location-Based Recyclers',
      desc: 'Locate nearby admin-verified recycling centers on an interactive OpenStreetMap view with Haversine distance sorting & Google Maps navigation.',
    },
    {
      icon: Truck,
      title: 'Doorstep Collection & Tracking',
      desc: 'Schedule doorstep pickups directly with verified recyclers and track every milestone from Pending to Recycled.',
    },
  ];

  const rolesSummary = [
    {
      title: 'Citizens & Households',
      points: [
        'Scan or capture e-waste photos with camera',
        'Correct AI predictions manually if uncertain',
        'Discover nearby verified recycling facilities',
        'Schedule & track doorstep pickups',
      ],
      cta: 'Register as Citizen',
      to: '/register?role=user',
    },
    {
      title: 'Recycling Organizations',
      points: [
        'Register facility credentials & license details',
        'Receive incoming requests matching accepted streams',
        'Schedule collection windows & update pickup stages',
        'Track monthly collection volumes & history',
      ],
      cta: 'Register Organization',
      to: '/register?role=organization',
    },
    {
      title: 'Platform Administrators',
      points: [
        'Verify & approve recycling organizations',
        'Manage users & waste category disposal rules',
        'Monitor every pickup status & audit timeline',
        'View live charts & estimated impact metrics',
      ],
      cta: 'Admin Login',
      to: '/login',
    },
  ];

  return (
    <div>
      {/* Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-br from-forest-950 via-forest-900 to-emerald-900 text-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 sm:py-24 grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-7 space-y-6">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-400/30 text-emerald-200 text-xs font-semibold">
              <Leaf className="w-3.5 h-3.5" />
              SDG 11 & SDG 12 • India E-Waste Rules 2022 Aligned
            </div>
            <h1 className="text-3xl sm:text-5xl font-extrabold tracking-tight leading-tight">
              Responsible E-Waste Recycling, Powered by{' '}
              <span className="text-emerald-400">Calibrated Vision AI</span>
            </h1>
            <p className="text-base sm:text-lg text-slate-200 max-w-2xl leading-relaxed">
              Photograph discarded batteries, circuit boards, CFL bulbs, or smartphones to get instant AI
              categorization, hazard safety checklists, nearby verified recyclers, and tracked doorstep pickups.
            </p>
            <div className="flex flex-wrap items-center gap-4 pt-2">
              {isAuthenticated ? (
                <Link
                  to={getDashboardPathForRole(role)}
                  className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-forest-950 font-bold text-sm shadow-lg transition-all"
                >
                  Open My Dashboard
                  <ArrowRight className="w-4 h-4" />
                </Link>
              ) : (
                <>
                  <Link
                    to="/register"
                    className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-forest-950 font-bold text-sm shadow-lg transition-all"
                  >
                    Start Recycling Today
                    <ArrowRight className="w-4 h-4" />
                  </Link>
                  <Link
                    to="/login"
                    className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-white/10 hover:bg-white/20 text-white font-semibold text-sm border border-white/20 transition-all"
                  >
                    Sign In to Portal
                  </Link>
                </>
              )}
              <Link
                to="/categories"
                className="text-sm font-medium text-emerald-300 hover:text-emerald-200 underline underline-offset-4"
              >
                Explore 7 E-Waste Categories
              </Link>
            </div>
          </div>

          <div className="lg:col-span-5">
            <div className="rounded-3xl bg-white/10 backdrop-blur-md border border-white/15 p-6 space-y-5 shadow-2xl">
              <div className="flex items-center justify-between border-b border-white/10 pb-4">
                <div className="flex items-center gap-2.5">
                  <div className="w-10 h-10 rounded-xl bg-emerald-500/20 text-emerald-300 flex items-center justify-center">
                    <Cpu className="w-5 h-5" />
                  </div>
                  <div>
                    <p className="text-sm font-bold text-white">EfficientNet-B0 INT8 Engine</p>
                    <p className="text-xs text-emerald-200">Calibrated ONNX Runtime Inference</p>
                  </div>
                </div>
                <span className="px-2.5 py-1 rounded-full bg-emerald-500/20 text-emerald-200 text-xs font-semibold">
                  90.1% Acc
                </span>
              </div>

              <div className="grid grid-cols-2 gap-3 text-sm">
                <div className="rounded-2xl bg-forest-950/60 border border-white/10 p-4">
                  <p className="text-xs text-slate-300">Model Classes</p>
                  <p className="text-2xl font-extrabold text-white mt-1">7</p>
                  <p className="text-[11px] text-emerald-300 mt-0.5">Battery to CRT & PCB</p>
                </div>
                <div className="rounded-2xl bg-forest-950/60 border border-white/10 p-4">
                  <p className="text-xs text-slate-300">Confidence Guard</p>
                  <p className="text-2xl font-extrabold text-white mt-1">65%</p>
                  <p className="text-[11px] text-emerald-300 mt-0.5">Manual override ready</p>
                </div>
                <div className="rounded-2xl bg-forest-950/60 border border-white/10 p-4">
                  <p className="text-xs text-slate-300">Privacy Masking</p>
                  <p className="text-2xl font-extrabold text-white mt-1">RBAC</p>
                  <p className="text-[11px] text-emerald-300 mt-0.5">Protected pickup details</p>
                </div>
                <div className="rounded-2xl bg-forest-950/60 border border-white/10 p-4">
                  <p className="text-xs text-slate-300">Maps & Routing</p>
                  <p className="text-2xl font-extrabold text-white mt-1">OSM</p>
                  <p className="text-[11px] text-emerald-300 mt-0.5">Leaflet + Google Directions</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Core Capabilities */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <div className="text-center max-w-2xl mx-auto mb-12">
          <h2 className="text-2xl sm:text-3xl font-bold text-slate-900">End-to-End Smart E-Waste Workflow</h2>
          <p className="text-slate-600 mt-2 text-sm sm:text-base">
            From classifying hazardous components with computer vision to verified doorstep collection.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
          {features.map((feat) => {
            const Icon = feat.icon;
            return (
              <div
                key={feat.title}
                className="rounded-2xl bg-white border border-slate-200 p-6 shadow-sm hover:shadow-md hover:border-emerald-300 transition-all"
              >
                <div className="w-11 h-11 rounded-xl bg-emerald-50 text-emerald-700 flex items-center justify-center mb-4">
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="font-bold text-slate-900 text-base">{feat.title}</h3>
                <p className="text-sm text-slate-600 mt-2 leading-relaxed">{feat.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Three Roles Section */}
      <section className="bg-white border-y border-slate-200 py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col sm:flex-row sm:items-end justify-between mb-10 gap-4">
            <div>
              <h2 className="text-2xl sm:text-3xl font-bold text-slate-900">Built for Every Ecosystem Role</h2>
              <p className="text-slate-600 mt-1 text-sm">
                Strict backend-enforced role authorization across citizens, verified organizations, and admins.
              </p>
            </div>
            <Link
              to="/how-it-works"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-emerald-700 hover:text-emerald-800"
            >
              See step-by-step lifecycle <ArrowRight className="w-4 h-4" />
            </Link>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {rolesSummary.map((r) => (
              <div key={r.title} className="rounded-2xl bg-slate-50 border border-slate-200 p-6 flex flex-col justify-between">
                <div>
                  <div className="flex items-center gap-2 mb-4">
                    <Building2 className="w-5 h-5 text-emerald-700" />
                    <h3 className="font-bold text-lg text-slate-900">{r.title}</h3>
                  </div>
                  <ul className="space-y-2.5">
                    {r.points.map((pt) => (
                      <li key={pt} className="flex items-start gap-2 text-sm text-slate-700">
                        <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                        <span>{pt}</span>
                      </li>
                    ))}
                  </ul>
                </div>
                <Link
                  to={r.to}
                  className="mt-6 inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-forest-900 hover:bg-forest-800 text-white text-sm font-semibold transition-colors"
                >
                  {r.cta}
                  <ArrowRight className="w-4 h-4" />
                </Link>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
