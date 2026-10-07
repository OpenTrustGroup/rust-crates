//! Implementation for Fuchsia Zircon
use crate::Error;
use core::mem::MaybeUninit;

pub use crate::util::{inner_u32, inner_u64};

// This tree targets the 2018-era Zircon ABI, where zx_cprng_draw takes three
// arguments and draws at most ZX_CPRNG_DRAW_MAX_LEN bytes per call:
//
//     zx_status_t zx_cprng_draw(void* buffer, size_t len, size_t* actual);
//
// Upstream declares the modern two-argument form. Calling that against this
// kernel leaves the `actual` out-pointer as whatever the caller happened to
// leave in x2, and sys_cprng_draw then writes the draw length through it -- a
// wild eight-byte store on every draw, which corrupts the heap whenever the
// stale register value points at live memory.
//
// Bind to the vDSO's _zx_cprng_draw alias rather than zx_cprng_draw. Binaries
// here wrap zx_cprng_draw to repair the prebuilt std's two-argument call, and
// that wrap must not intercept this call, which already passes `actual`.
#[link(name = "zircon")]
unsafe extern "C" {
    #[link_name = "_zx_cprng_draw"]
    fn zx_cprng_draw(buffer: *mut u8, length: usize, actual: *mut usize) -> i32;
}

const ZX_CPRNG_DRAW_MAX_LEN: usize = 256;

#[inline]
pub fn fill_inner(dest: &mut [MaybeUninit<u8>]) -> Result<(), Error> {
    let mut filled = 0;
    while filled < dest.len() {
        let chunk = core::cmp::min(dest.len() - filled, ZX_CPRNG_DRAW_MAX_LEN);
        let mut actual: usize = 0;
        let status = unsafe {
            zx_cprng_draw(
                dest.as_mut_ptr().add(filled).cast::<u8>(),
                chunk,
                &mut actual,
            )
        };
        if status != 0 || actual == 0 {
            return Err(Error::UNEXPECTED);
        }
        filled += actual;
    }
    Ok(())
}
