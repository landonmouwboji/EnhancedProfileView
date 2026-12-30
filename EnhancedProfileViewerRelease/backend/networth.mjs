import { ProfileNetworthCalculator } from 'skyhelper-networth';
let input = '';
for await (const chunk of process.stdin) input += chunk;
try {
    const p = JSON.parse(input);
    const calc = new ProfileNetworthCalculator(p.profileData, p.museumData ?? undefined, p.bankBalance ?? 0);
    const result = await calc.getNetworth({onlyNetworth:true});
    process.stdout.write(JSON.stringify({networth: result.networth, noInventory: result.noInventory}), () => process.exit(0));
} catch (err) { console.error('SkyHelper calculation failed:', err?.name); process.exit(1); }
