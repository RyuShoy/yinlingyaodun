// npm run brand  ·  只从界面实际使用的 brand.svg 导出图标，不裁剪旧位图。
const { chromium } = require('playwright-core')
const fs = require('node:fs')
const path = require('node:path')
const root = path.dirname(__dirname)
const sizes = [16, 20, 24, 28, 32, 40, 48, 64, 96, 128, 256]
const source = fs.readFileSync(path.join(__dirname, 'src/components/brand.svg'))
const svg = 'data:image/svg+xml;base64,' + source.toString('base64')

function save(file, bytes) {
  const dest = path.join(root, file)
  fs.mkdirSync(path.dirname(dest), {recursive:true})
  fs.writeFileSync(dest, bytes)
}

// 32 位 Windows 图标的每一帧由位图头、倒序 BGRA 像素和对齐的透明掩码组成。
function bitmap(size, rgba) {
  const stride = Math.ceil(size / 32) * 4
  const mask = 40 + size * size * 4
  const data = Buffer.alloc(mask + stride * size)
  data.writeUInt32LE(40, 0)
  data.writeUInt32LE(size, 4)
  data.writeUInt32LE(size * 2, 8)
  data.writeUInt16LE(1, 12)
  data.writeUInt16LE(32, 14)
  data.writeUInt32LE(data.length - 40, 20)
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const i = ((size - 1 - y) * size + x) * 4
      const p = 40 + (y * size + x) * 4
      data[p] = rgba[i + 2]
      data[p + 1] = rgba[i + 1]
      data[p + 2] = rgba[i]
      data[p + 3] = rgba[i + 3]
      if (!rgba[i + 3]) data[mask + y * stride + (x >> 3)] |= 128 >> (x % 8)
    }
  }
  return data
}

function ico(frames) {
  const header = Buffer.alloc(6 + 16 * frames.length)
  header.writeUInt16LE(1, 2)
  header.writeUInt16LE(frames.length, 4)
  let offset = header.length
  const images = frames.map(({size, rgba}, n) => {
    const body = bitmap(size, Buffer.from(rgba, 'base64'))
    const i = 6 + n * 16
    header[i] = header[i + 1] = size % 256
    header.writeUInt16LE(1, i + 4)
    header.writeUInt16LE(32, i + 6)
    header.writeUInt32LE(body.length, i + 8)
    header.writeUInt32LE(offset, i + 12)
    offset += body.length
    return body
  })
  return Buffer.concat([header, ...images])
}

async function main() {
  const browser = await chromium.launch({channel:'msedge', headless:true})
  try {
    const page = await browser.newPage({viewport:{width:1080,height:300},deviceScaleFactor:6})
    const css = fs.readFileSync(path.join(__dirname, 'src/styles/elder.css'), 'utf8')
    await page.setContent('<meta charset="utf-8"><style>' + css +
      'body{background:transparent} .wordmark{padding:4px}</style>' +
      '<div class="wordmark"><img width="38" height="42" src="' + svg + '">银龄药盾</div>')
    const frames = await page.evaluate(async sizes => {
      const img = document.querySelector('.wordmark img')
      await img.decode()
      await document.fonts.ready
      return sizes.map(size => {
        const canvas = document.createElement('canvas')
        canvas.width = canvas.height = size
        const ctx = canvas.getContext('2d')
        const width = size * 40 / 44
        ctx.drawImage(img, (size - width) / 2, 0, width, size)
        const pixels = ctx.getImageData(0, 0, size, size).data
        let bytes = ''
        for (let i=0; i<pixels.length; i+=8192)
          bytes += String.fromCharCode(...pixels.subarray(i, i+8192))
        return {size, rgba:btoa(bytes), png:size===256 ? canvas.toDataURL().split(',')[1] : null}
      })
    }, sizes)
    const wordmark = await page.locator('.wordmark').screenshot({omitBackground:true})
    const icons = ico(frames)
    for (const file of ['app_src/app.ico','backend/app.ico','app/银龄药盾.ico','frontend/public/favicon.ico'])
      save(file, icons)
    save('docs/app_icon_preview.png', Buffer.from(frames.at(-1).png, 'base64'))
    save('applogo.png', wordmark)
    console.log('已导出横版标识、透明盾牌和多尺寸图标', sizes.join(', '))
  } finally {
    await browser.close()
  }
}

main().catch(err => {console.error(err);process.exitCode=1})
