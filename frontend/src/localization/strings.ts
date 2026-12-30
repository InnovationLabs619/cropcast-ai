// English / Telugu (romanised + script for key terms) farmer-facing strings.
// Everyday spoken Telugu wording, per user preference.
export type Lang = 'en' | 'te'
export const strings = {
  en: {
    home: 'Home', myFarms: 'My Farms', myCrops: 'My Tomato Crops', markets: 'Market Prices',
    forecast: 'Price Forecast', alerts: 'Alerts', notifications: 'Notifications',
    welcome: 'Welcome', expectedHarvest: 'Expected Harvest', localPrice: 'Local Market Price',
    supplyRisk: 'Regional Supply Risk', latestAlerts: 'Latest Agricultural Alerts',
    addFarm: 'Add Farm', registerCrop: 'Register Tomato Crop', save: 'Save', cancel: 'Cancel',
    delete: 'Delete', edit: 'Edit', logout: 'Logout', loading: 'Loading…',
    sampleNote: 'Sample/demo data — real mandi data not connected yet',
    perQuintal: '₹/quintal', riskLow: 'LOW — normal supply', riskModerate: 'MODERATE — supply elevated, monitor',
    riskHigh: 'HIGH — potential oversupply', compareMandis: 'Compare nearby mandis before selling.',
    predicted: 'Predicted (not guaranteed)', weather: 'Weather',
  },
  te: {
    home: 'హోమ్', myFarms: 'నా పొలాలు', myCrops: 'నా టమాటా పంటలు', markets: 'మార్కెట్ ధరలు',
    forecast: 'ధర అంచనా', alerts: 'హెచ్చరికలు', notifications: 'నోటిఫికేషన్లు',
    welcome: 'స్వాగతం', expectedHarvest: 'కోత సమయం', localPrice: 'దగ్గరి మార్కెట్ ధర',
    supplyRisk: 'ప్రాంతంలో సప్లై రిస్క్', latestAlerts: 'కొత్త హెచ్చరికలు',
    addFarm: 'పొలం చేర్చండి', registerCrop: 'టమాటా పంట నమోదు చేయండి', save: 'సేవ్ చేయండి', cancel: 'రద్దు',
    delete: 'తీసేయండి', edit: 'మార్చండి', logout: 'లాగౌట్', loading: 'లోడ్ అవుతోంది…',
    sampleNote: 'ఇది నమూనా (sample) డేటా — నిజమైన మండి డేటా ఇంకా కనెక్ట్ కాలేదు',
    perQuintal: '₹/క్వింటాల్', riskLow: 'తక్కువ — సాధారణ సప్లై', riskModerate: 'మధ్యస్థం — సప్లై ఎక్కువ, గమనించండి',
    riskHigh: 'ఎక్కువ — అధిక సప్లై వచ్చే అవకాశం', compareMandis: 'అమ్మే ముందు దగ్గరి మండిల ధరలు compare చేయండి.',
    predicted: 'అంచనా మాత్రమే (guarantee కాదు)', weather: 'వాతావరణం',
  },
} as const
export type Strings = typeof strings.en
