/**
 * 从 npm 官方源取回干净的 esbuild 二进制，写到指定路径。
 *
 * 用法: node tools\fetch_esbuild.js [输出路径]
 * 默认输出: %TEMP%\esbuild-official.exe
 *
 * 背景：frontend/node_modules/@esbuild/win32-x64/esbuild.exe 被替换为
 *      一个 12.5MB、带 requireAdministrator 清单的变体，且替换回官方
 *      文件后会被自动写回。本脚本用于取回官方二进制做对比与替换。
 */

const fs = require('fs')
const zlib = require('zlib')
const crypto = require('crypto')
const path = require('path')
const os = require('os')

const VERSION = '0.21.5'
const URL = `https://registry.npmjs.org/@esbuild/win32-x64/-/win32-x64-${VERSION}.tgz`
const EXPECTED_SHA256 = 'B868C8D988FFE76006C03C91F856312C312E42E2F3932A6BB56D7F4A1790C8B3'

const OUT = process.argv[2] || path.join(os.tmpdir(), 'esbuild-official.exe')

/** 极简 tar 解析 */
function untar(buf) {
  const files = []
  let off = 0
  while (off + 512 <= buf.length) {
    const name = buf.toString('utf8', off, off + 100).replace(/\0.*$/, '').trim()
    if (!name) {
      off += 512
      continue
    }
    const sizeStr = buf.toString('utf8', off + 124, off + 136).replace(/\0.*$/, '').trim()
    const size = parseInt(sizeStr || '0', 8)
    files.push({ name, size, start: off + 512 })
    off = off + 512 + Math.ceil(size / 512) * 512
  }
  return files
}

async function main() {
  console.log(`下载 ${URL}`)
  const res = await fetch(URL)
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  const raw = Buffer.from(await res.arrayBuffer())

  const files = untar(zlib.gunzipSync(raw))
  const exe = files.find((f) => f.name.endsWith('esbuild.exe'))
  if (!exe) throw new Error('包内未找到 esbuild.exe')

  const data = zlib.gunzipSync(raw).subarray(exe.start, exe.start + exe.size)
  const sha = crypto.createHash('sha256').update(data).digest('hex').toUpperCase()

  console.log(`  官方 esbuild.exe: ${data.length} 字节`)
  console.log(`  SHA256: ${sha}`)

  if (data.length !== 9913856 || sha !== EXPECTED_SHA256) {
    throw new Error(`指纹不符（期望 ${EXPECTED_SHA256} / 9913856 字节）`)
  }

  fs.writeFileSync(OUT, data)
  console.log(`\n已写入: ${OUT}`)
  console.log('注意：若写入 node_modules 内或其他 esbuild.exe 路径，可能被自动写回。')
}

main().catch((e) => {
  console.error('失败:', e.message)
  process.exit(1)
})
