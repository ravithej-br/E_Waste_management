import React from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowDown,
  ArrowRight,
  BatteryCharging,
  Camera,
  Check,
  MapPin,
  Recycle,
  Truck,
} from 'lucide-react';
import { useAuth, getDashboardPathForRole } from '../../context/AuthContext';

const STEPS = [
  { icon: Camera, title: 'Scan your e-waste', description: 'Take a photo or upload an image.' },
  { icon: Check, title: 'Get safe guidance', description: 'See handling and disposal advice.' },
  { icon: MapPin, title: 'Find a recycler', description: 'Explore nearby verified facilities.' },
  { icon: Truck, title: 'Arrange collection', description: 'Request and track a pickup.' },
];

export default function LandingPage() {
  const { isAuthenticated, role } = useAuth();
  const scanPath = isAuthenticated ? '/user/scanner' : '/login';

  return (
    <div className="bg-white">
      <section className="relative overflow-hidden bg-[#f3f8f3]">
        <div className="mx-auto grid max-w-7xl items-center gap-12 px-4 py-16 sm:px-6 sm:py-20 lg:grid-cols-2 lg:px-8 lg:py-24">
          <div className="relative z-10">
            <p className="mb-5 inline-flex items-center gap-2 rounded-full border border-emerald-200 bg-white px-3 py-1.5 text-xs font-semibold text-emerald-800">
              <span className="h-2 w-2 rounded-full bg-emerald-500" />
              A better way to recycle electronics
            </p>
            <h1 className="max-w-2xl text-4xl font-bold leading-tight tracking-tight text-slate-950 sm:text-5xl lg:text-6xl">
              Give E-Waste a Responsible Second Life.
            </h1>
            <p className="mt-5 max-w-xl text-base leading-7 text-slate-600 sm:text-lg">
              Identify electronic waste, discover nearby recyclers and arrange doorstep collection – all in one place.
            </p>
            <div className="mt-8 flex flex-col gap-3 sm:flex-row">
              <Link
                to={scanPath}
                className="inline-flex items-center justify-center gap-2 rounded-xl bg-forest-900 px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-forest-800"
              >
                Scan Your E-Waste <ArrowRight className="h-4 w-4" />
              </Link>
              <a
                href="#how-it-works"
                className="inline-flex items-center justify-center gap-2 rounded-xl border border-slate-300 bg-white px-5 py-3 text-sm font-semibold text-slate-700 transition hover:border-emerald-400 hover:text-forest-900"
              >
                Explore How It Works <ArrowDown className="h-4 w-4" />
              </a>
              {isAuthenticated && (
                <Link
                  to={getDashboardPathForRole(role)}
                  className="inline-flex items-center justify-center rounded-xl px-4 py-3 text-sm font-semibold text-emerald-800 hover:bg-emerald-50"
                >
                  Open dashboard
                </Link>
              )}
            </div>
          </div>

          <div className="relative mx-auto w-full max-w-xl" aria-label="Illustration of responsible e-waste recycling">
            <div className="absolute -left-8 top-12 h-32 w-32 rounded-full bg-emerald-200/60 blur-2xl" />
            <div className="absolute -right-4 bottom-8 h-40 w-40 rounded-full bg-lime-200/70 blur-2xl" />
            <div className="relative rounded-[2rem] border border-emerald-100 bg-white p-5 shadow-xl shadow-emerald-950/5 sm:p-8">
              <div className="flex items-center justify-between border-b border-slate-100 pb-5">
                <div>
                  <p className="text-sm font-bold text-slate-900">Your next item, responsibly handled</p>
                  <p className="mt-1 text-xs text-slate-500">A simple path from device to recycler</p>
                </div>
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-emerald-800">
                  <Recycle className="h-5 w-5" />
                </div>
              </div>
              <div className="relative my-7 grid grid-cols-3 items-center gap-3">
                <div className="flex h-28 flex-col items-center justify-center rounded-2xl border border-slate-100 bg-slate-50 text-slate-600">
                  <BatteryCharging className="h-8 w-8 text-emerald-700" />
                  <span className="mt-2 text-xs font-semibold">Old device</span>
                </div>
                <div className="flex items-center justify-center text-emerald-600">
                  <ArrowRight className="h-5 w-5" />
                </div>
                <div className="flex h-28 flex-col items-center justify-center rounded-2xl bg-emerald-50 text-emerald-900">
                  <Recycle className="h-8 w-8" />
                  <span className="mt-2 text-xs font-semibold">Reuse & recycle</span>
                </div>
              </div>
              <div className="flex items-center gap-3 rounded-xl border border-emerald-100 bg-[#f6faf6] p-3.5">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-white text-emerald-700 shadow-sm">
                  <MapPin className="h-4 w-4" />
                </div>
                <div>
                  <p className="text-xs font-semibold text-slate-900">Find a verified recycler near you</p>
                  <p className="mt-0.5 text-[11px] text-slate-500">Explore options and plan a collection</p>
                </div>
                <Check className="ml-auto h-4 w-4 shrink-0 text-emerald-700" />
              </div>
            </div>
          </div>
        </div>
      </section>

      <section id="how-it-works" className="scroll-mt-24 px-4 py-16 sm:px-6 lg:px-8 lg:py-20">
        <div className="mx-auto max-w-7xl">
          <div className="mb-9 max-w-xl">
            <p className="text-sm font-semibold text-emerald-700">How it works</p>
            <h2 className="mt-2 text-3xl font-bold tracking-tight text-slate-950">Four steps to responsible disposal</h2>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {STEPS.map(({ icon: Icon, title, description }, index) => (
              <article key={title} className="rounded-2xl border border-slate-200 bg-white p-5 transition hover:-translate-y-0.5 hover:border-emerald-300 hover:shadow-md">
                <div className="flex items-center justify-between">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-emerald-800">
                    <Icon className="h-5 w-5" />
                  </div>
                  <span className="text-xs font-semibold text-slate-400">0{index + 1}</span>
                </div>
                <h3 className="mt-5 font-semibold text-slate-900">{title}</h3>
                <p className="mt-1.5 text-sm leading-6 text-slate-600">{description}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="border-y border-emerald-100 bg-[#f6faf6] px-4 py-12 sm:px-6 lg:px-8">
        <div className="mx-auto flex max-w-7xl flex-col items-start justify-between gap-5 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-xl font-bold text-slate-950">Small actions make a meaningful difference.</h2>
            <p className="mt-1 text-sm text-slate-600">Keep electronics out of general waste and connect with responsible recyclers.</p>
          </div>
          <Link to={scanPath} className="inline-flex shrink-0 items-center gap-2 rounded-xl bg-forest-900 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-forest-800">
            Get started <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </section>
    </div>
  );
}
