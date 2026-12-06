import React from 'react';
import { Link } from 'react-router-dom';
import { Camera, ShieldAlert, MapPin, Truck, CheckCircle, ArrowRight } from 'lucide-react';

const STEPS = [
  {
    num: '01',
    icon: Camera,
    title: 'Capture or Upload E-Waste Image',
    desc: 'Open the AI Scanner on mobile or desktop. Upload a JPG/PNG/WebP image or capture live using your camera. Optional 67% Subject Focus crop removes wide background clutter.',
  },
  {
    num: '02',
    icon: ShieldAlert,
    title: 'Review AI Prediction & Disposal Guidance',
    desc: 'Our EfficientNet-B0 ONNX classifier outputs the predicted category and calibrated confidence. If confidence is low, select or correct the category manually and review toxic hazards and safe handling steps.',
  },
  {
    num: '03',
    icon: MapPin,
    title: 'Locate Nearby Verified Organizations',
    desc: 'Grant browser location (or enter your Bengaluru PIN/address manually) to view admin-verified recycling centers sorted by distance on an interactive Leaflet map with Google Maps directions.',
  },
  {
    num: '04',
    icon: Truck,
    title: 'Request Doorstep Pickup & Track Lifecycle',
    desc: 'Submit your address, preferred date/time, and quantity. The selected organization accepts, schedules, marks Picked Up, and completes recycling — updating your timeline and notifications in real time.',
  },
];

export default function HowItWorksPage() {
  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-10">
      <div className="text-center max-w-2xl mx-auto">
        <h1 className="text-3xl font-extrabold text-slate-900">How EcoScan Works</h1>
        <p className="text-slate-600 mt-2">
          A four-stage guided pipeline connecting AI waste recognition with verified doorstep collection.
        </p>
      </div>

      <div className="space-y-5">
        {STEPS.map((step) => {
          const Icon = step.icon;
          return (
            <div
              key={step.num}
              className="rounded-2xl bg-white border border-slate-200 p-6 flex flex-col sm:flex-row items-start gap-5 shadow-sm"
            >
              <div className="flex items-center gap-3 shrink-0">
                <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-forest-900 text-emerald-300">
                  STEP {step.num}
                </span>
                <div className="w-11 h-11 rounded-xl bg-emerald-50 text-emerald-700 flex items-center justify-center">
                  <Icon className="w-5 h-5" />
                </div>
              </div>
              <div>
                <h2 className="text-lg font-bold text-slate-900">{step.title}</h2>
                <p className="text-sm text-slate-600 mt-1.5 leading-relaxed">{step.desc}</p>
              </div>
            </div>
          );
        })}
      </div>

      <div className="rounded-2xl bg-forest-900 text-white p-8 flex flex-col sm:flex-row items-center justify-between gap-4">
        <div className="flex items-start gap-3">
          <CheckCircle className="w-6 h-6 text-emerald-400 shrink-0 mt-0.5" />
          <div>
            <h3 className="font-bold text-lg">Ready to scan your first electronic item?</h3>
            <p className="text-sm text-slate-300 mt-0.5">
              Sign up in seconds or use our demo credentials on the login page to explore all dashboards.
            </p>
          </div>
        </div>
        <Link
          to="/login"
          className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-forest-950 font-bold text-sm shrink-0"
        >
          Try Live Demo <ArrowRight className="w-4 h-4" />
        </Link>
      </div>
    </div>
  );
}
