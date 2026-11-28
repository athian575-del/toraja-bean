import seedTax from '../../../config/seed_tax.json';

const PTKP_RATES = seedTax.tax_ptkp;
const BRACKETS = seedTax.tax_brackets;
const BPJS_RATES = seedTax.tax_rates;

export const calculateTax = (komponen, workerFlags) => {
  const { pokok = 0, lembur = 0, makan = 0, transport = 0, tunj_lain = 0 } = komponen;
  const { npwp_ada = 0, ikut_bpjs_kes = 0, ikut_bpjs_tk = 0, status_ptkp = 'TK/0' } = workerFlags;

  const brutoBpjs = pokok + tunj_lain;
  const brutoPph = pokok + lembur + makan + transport + tunj_lain;

  let pot_bpjs_kes = 0;
  let pot_bpjs_tk_jht = 0;
  let pot_bpjs_tk_jp = 0;

  // BPJS Kes
  if (Number(ikut_bpjs_kes) === 1) {
    const rateKes = BPJS_RATES.find(r => r.kode === 'BPJS_KES')?.rate_bp || 100; // 1%
    const capKes = BPJS_RATES.find(r => r.kode === 'BPJS_KES_CAP')?.rate_bp || 1200000000;
    const baseKes = Math.min(brutoBpjs, capKes);
    pot_bpjs_kes = Math.floor((baseKes * rateKes) / 10000);
  }

  // BPJS TK
  if (Number(ikut_bpjs_tk) === 1) {
    const jpCap = BPJS_RATES.find(r => r.kode === 'BPJS_TK_JP_CAP')?.rate_bp || 1004230000;
    const jhtRate = BPJS_RATES.find(r => r.kode === 'BPJS_TK_JHT')?.rate_bp || 200; // 2%
    const jpRate = BPJS_RATES.find(r => r.kode === 'BPJS_TK_JP')?.rate_bp || 100; // 1%
    
    pot_bpjs_tk_jht = Math.floor((brutoBpjs * jhtRate) / 10000);
    const baseJp = Math.min(brutoBpjs, jpCap);
    pot_bpjs_tk_jp = Math.floor((baseJp * jpRate) / 10000);
  }

  const pot_bpjs_tk = pot_bpjs_tk_jht + pot_bpjs_tk_jp;

  // PPh 21
  const bjRate = BPJS_RATES.find(r => r.kode === 'BIAYA_JABATAN')?.rate_bp || 500;
  const bjCap = BPJS_RATES.find(r => r.kode === 'BIAYA_JABATAN_CAP')?.rate_bp || 50000000;
  const biayaJabatan = Math.min(Math.floor((brutoPph * bjRate) / 10000), bjCap);

  const nettoSbulan = brutoPph - biayaJabatan - pot_bpjs_tk_jht - pot_bpjs_tk_jp;
    
  const nettoStahun = nettoSbulan * 12; // annualized
  const ptkpNom = PTKP_RATES.find(p => p.kode === status_ptkp)?.nominal || 5400000000;
  
  const pkp = nettoStahun - ptkpNom;
  let pph21 = 0;

  if (pkp > 0) {
    let sisaPkp = pkp;
    let taxYearly = 0;
    for (const b of BRACKETS) {
      if (sisaPkp <= 0) break;
      const lebar = b.threshold_max > 0 ? (b.threshold_max - b.threshold_min) : sisaPkp;
      const kena = Math.min(sisaPkp, lebar);
      taxYearly += Math.floor((kena * b.rate_bp) / 10000);
      sisaPkp -= kena;
    }
    let pph21Monthly = Math.floor(taxYearly / 12);
    // Jika tidak ada NPWP, tarif pph21 naik 20% (+20%)
    if (Number(npwp_ada) !== 1) {
      pph21Monthly = Math.floor((pph21Monthly * 12000) / 10000);
    }
    pph21 = pph21Monthly;
  }

  return { pot_bpjs_kes, pot_bpjs_tk, pot_pph21: pph21, pot_bpjs_tk_jht, pot_bpjs_tk_jp };
};
