<script setup>
defineProps({ scene: String })
</script>

<template>
  <svg class="art" viewBox="0 0 370 230" fill="none" aria-hidden="true" focusable="false" stroke-linecap="round" stroke-linejoin="round">
    <g v-if="scene==='photo'">
      <path fill="#b6dbcb" d="M57 179C5 127 73 54 133 66c73 15 92-76 161-34s27 92 42 124c17 39-41 53-137 51S84 206 57 179Z"/>
      <path d="M273 173q-20-94 78-112-9 82-78 112Z" fill="#70b59e"/>
      <path d="M278 170q30-69 65-100M293 142l34-21m-18-3 4-25" stroke="#297c69" stroke-width="2"/>
      <path d="M72 190Q21 166 24 105q55 13 62 81" fill="#61a889"/>
      <path d="M39 128q24 22 36 57" stroke="#357c63" stroke-width="2.4"/>
      <ellipse cx="188" cy="202" rx="142" ry="9" fill="#94c2ac"/>
      <!-- Folded leaflet and carton -->
      <g transform="translate(224 33) rotate(15 48 71)">
        <path d="M2 5h41l12 6 6-6h45v132H64l-9 4-15-4H2Z" fill="#fffdf0"/>
        <path d="M44 5l11 6 6-6v132l-6 4-11-4Z" fill="#e3dec4"/>
        <path d="M75 19v22M64 30h22" stroke="#e07340" stroke-width="8" stroke-linecap="butt"/>
        <path d="M12 23h21m-21 9h18M12 42h22m33 11h30m-30 9h30m-30 9h23m-23 15h30m-30 9h26m-26 9h30" stroke="#769487" stroke-width="3"/>
      </g>
      <g transform="rotate(-8 154 130)">
        <rect x="78" y="54" width="31" height="20" rx="5" fill="#143d38"/>
        <rect x="78" y="56" width="31" height="7" rx="3" fill="#eca04c"/>
        <path d="M116 72l15-23q2-4 9-4h52q6 0 9 5l13 22" fill="#144841"/>
        <path d="M107 74l17-24q2-4 9-4h52q6 0 9 5l13 23" fill="#357b6d"/>
        <path d="M141 55h34" stroke="#ffe6aa" stroke-width="5"/>
        <rect x="70" y="69" width="203" height="120" rx="19" fill="#123e38"/>
        <rect x="59" y="66" width="203" height="120" rx="18" fill="#207561"/>
        <path d="M59 97V84q0-18 18-18h167q18 0 18 18v13Z" fill="#fff9e4"/>
        <path d="M61 173q4 13 17 13h165q14 0 18-13" fill="#145347"/>
        <path d="M75 111v49m7-49v49m7-49v49" stroke="#155645" stroke-width="3"/>
        <rect x="75" y="77" width="25" height="10" rx="3" fill="#244942"/>
        <rect x="78" y="79" width="10" height="5" rx="1.5" fill="#98cabb"/>
        <circle cx="240" cy="82" r="6" fill="#ef9551"/>
        <circle cx="178" cy="136" r="61" fill="#0c493f"/>
        <circle cx="168" cy="130" r="61" fill="#fff9e7"/>
        <circle cx="168" cy="130" r="54" stroke="#dfd6bd" stroke-width="2"/>
        <circle cx="168" cy="130" r="48" fill="#214e47"/>
        <circle cx="168" cy="130" r="40" fill="#0c332f"/>
        <circle cx="168" cy="130" r="31" fill="#276860"/>
        <circle cx="168" cy="130" r="19" fill="#092f2b"/>
        <path d="M142 130a26 26 0 0 1 21-25" stroke="#85cabc" stroke-width="6"/>
        <path d="M192 136q-2 13-18 18" stroke="#50988a" stroke-width="4"/>
        <circle cx="158" cy="117" r="6" fill="#fffce9"/>
        <circle cx="185" cy="133" r="3.2" fill="#f8e9c4"/>
      </g>
      <g transform="translate(247 174) rotate(-29 36 15)">
        <rect x="1" y="4" width="75" height="33" rx="16.5" fill="#d5c9a5"/>
        <rect width="75" height="33" rx="16.5" fill="#fffcf0"/>
        <path d="M36 0h22a16.5 16.5 0 0 1 0 33H36Z" fill="#e97e38"/>
        <path d="M36 30h22q13 0 16-14-1 19-16 20H36Z" fill="#bd5625"/>
        <path d="M46 6h11" stroke="#ffc782" stroke-width="4"/>
      </g>
      <path d="M52 46 40 36m34 3-3-18M39 65l-16-3" stroke="#df7c2d" stroke-width="5"/>
    </g>
    <g v-else-if="scene==='ask'">
      <path fill="#f3d8a3" d="M77 194q-55-38-27-85t89-47c68 7 83-66 145-26s13 72 52 115q45 61-120 54Z"/>
      <ellipse cx="191" cy="202" rx="131" ry="9" fill="#e6c386"/>
      <path d="M99 198C46 187 25 158 20 121q66-3 79 77Z" fill="#519380"/>
      <path d="M47 140q37 28 52 58" stroke="#225f50" stroke-width="2"/>
      <path d="M263 202q14-76 87-83-6 68-87 83Z" fill="#79a777"/>
      <path d="M266 200q31-46 70-69m-46 39 32-12m-31 12 7-20" stroke="#3a745d" stroke-width="2"/>
      <g transform="rotate(-8 151 105)">
        <path d="M53 100c0-45 44-76 98-76s99 31 99 76-44 76-99 76q-16 0-31-4l-46 20q-7 3-5-5l10-33q-26-20-26-54Z" fill="#b45c2e"/>
        <path d="M48 93c0-45 44-76 98-76s99 31 99 76-44 76-99 76q-16 0-31-4l-46 20q-7 3-5-5l10-33q-26-20-26-54Z" fill="#eb8e44"/>
        <path d="M67 74q14-29 52-38" stroke="#ffbe75" stroke-width="5"/>
        <path d="M117 79c0-31 53-36 53-6 0 20-26 17-26 37" stroke="#fffaf0" stroke-width="15"/>
        <circle cx="144" cy="134" r="8.5" fill="#fffaf0"/>
      </g>
      <g transform="rotate(6 239 144)">
        <path d="M169 135c0-34 35-61 80-61s81 27 81 61c0 17-8 32-23 43l9 25-37-11q-15 4-30 4c-45 0-80-27-80-61" fill="#dac6a4"/>
        <path d="M163 129c0-34 35-61 80-61s81 27 81 61c0 17-8 32-23 43l9 25-37-11q-15 4-30 4c-45 0-80-27-80-61" fill="#fffdf3"/>
        <g fill="#19564a">
          <circle cx="207" cy="131" r="9"/><circle cx="243" cy="131" r="9"/><circle cx="279" cy="131" r="9"/>
        </g>
      </g>
      <path d="m290 48 8-19m12 30 16-14m-3 33 19-4" stroke="#246858" stroke-width="5"/>
      <g transform="translate(100 188) rotate(-8)">
        <ellipse cx="23" cy="9" rx="23" ry="12" fill="#c9b38b"/>
        <path fill="#ecdfbf" d="M0 0h46v9q-2 10-23 10T0 9Z"/>
        <ellipse cx="23" rx="23" ry="12" fill="#fffdf1"/><path d="m12 10 20-21" stroke="#dac79e" stroke-width="3"/>
      </g>
    </g>
    <g v-else-if="scene==='bag'">
      <ellipse cx="194" cy="199" rx="148" ry="10" fill="#9ec8b5"/>
      <path d="M92 192Q17 164 29 87q71 29 63 105" fill="#72a891"/>
      <path d="M269 171Q228 58 344 28q0 103-75 143" fill="#8cba9b"/>
      <path d="M269 174q15-76 62-126M53 124q19 28 32 64" stroke="#44846a" stroke-width="3"/>
      <path d="M135 92V59q0-12 12-12h58q12 0 12 12v33" stroke="#185b4c" stroke-width="17"/>
      <rect x="85" y="79" width="212" height="121" rx="19" fill="#0f4c41"/>
      <rect x="66" y="79" width="212" height="121" rx="19" fill="#258069"/>
      <path d="M66 114V94q0-15 16-15h179q17 0 17 15v20" fill="#45a285"/>
      <path d="M66 114h212" stroke="#0e5848" stroke-width="4"/>
      <rect x="91" y="101" width="22" height="26" rx="5" fill="#ffbd70"/>
      <rect x="231" y="101" width="22" height="26" rx="5" fill="#ffbd70"/>
      <circle cx="172" cy="140" r="40" fill="#fff9e9"/>
      <path d="M172 116v48m-24-24h48" stroke="#d97d3c" stroke-width="16" stroke-linecap="butt"/>
      <g transform="rotate(10 291 161)">
        <rect x="259" y="117" width="68" height="86" rx="13" fill="#fff8e7"/>
        <rect x="255" y="106" width="76" height="23" rx="7" fill="#e38a3e"/>
        <path d="M260 151h66v36h-66Z" fill="#f9cc84"/><path d="M272 164h35m-35 11h25" stroke="#af6328" stroke-width="4"/>
      </g>
    </g>
    <g v-else-if="scene==='carton'">
      <ellipse cx="185" cy="186" rx="150" ry="10" fill="#bddaca"/>
      <path d="M42 58 67 39H326L301 58Z" fill="#f6e6c5"/>
      <path d="M301 58 326 39V165L301 184Z" fill="#d5c69f"/>
      <path d="M42 58H301V184H42Z" fill="#fffdf2" stroke="#decfab" stroke-width="1.5"/>
      <path d="M42 143H301V184H42Z" fill="#27806c"/>
      <path d="M301 143 326 124V165L301 184Z" fill="#105545"/>
      <path d="M42 138H301" stroke="#eda551" stroke-width="5" stroke-linecap="butt"/>
      <path d="M301 138 326 119" stroke="#ca7631" stroke-width="5" stroke-linecap="butt"/>
      <path d="M66 87H184" stroke="#164b42" stroke-width="13"/>
      <path d="M64 111H139M156 111H179" stroke="#84a89a" stroke-width="6"/>
      <path d="M63 163H127M239 163H275" stroke="#c4eddb" stroke-width="6"/>
      <circle cx="255" cy="97" r="25" fill="#fce7bf"/>
      <path d="M255 81V113M239 97H271" stroke="#d48039" stroke-width="10" stroke-linecap="butt"/>
    </g>
    <g v-else>
      <g transform="rotate(8 189 114)">
        <path d="M128 20h137v183H128Z" fill="#2e675c"/>
        <path d="M119 21h137v175H119Z" fill="#fffdf6"/>
        <path d="M142 50h66" stroke="#237568" stroke-width="10"/>
        <path d="M143 71h85m-85 17h99m-99 17h60m-60 18h89m-89 17h99m-99 17h59" stroke="#87a89d" stroke-width="5"/>
      </g>
      <g transform="translate(62 81) rotate(-12)">
        <rect width="107" height="129" rx="8" fill="#206956"/>
        <rect width="94" height="129" rx="5" fill="#fefcf1"/>
        <path d="M0 75h94v41H0Z" fill="#56a48b"/>
        <path d="M48 13v36M30 31h36" stroke="#e59043" stroke-width="12" stroke-linecap="butt"/>
        <path d="M19 88h48m-48 15h33" stroke="#fff7da" stroke-width="4"/>
      </g>
    </g>
  </svg>
</template>
