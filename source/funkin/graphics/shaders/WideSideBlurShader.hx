package funkin.graphics.shaders;

import openfl.filters.BitmapFilterShader;

/**
 * Cheap single-pass 9-tap blur used for the blurred side fill on wide displays.
 */
class WideSideBlurShader extends BitmapFilterShader
{
  @:glFragmentSource("#pragma header
    uniform vec2 uBlurOffset;

    vec4 sampleBlur(vec2 uv) {
      return texture2D(openfl_Texture, clamp(uv, vec2(0.0), vec2(1.0)));
    }

    void main(void) {
      vec2 uv = openfl_TextureCoordv;
      vec2 ox = vec2(uBlurOffset.x, 0.0);
      vec2 oy = vec2(0.0, uBlurOffset.y);

      vec4 sum = sampleBlur(uv) * 0.25;
      sum += sampleBlur(uv + ox) * 0.125;
      sum += sampleBlur(uv - ox) * 0.125;
      sum += sampleBlur(uv + oy) * 0.125;
      sum += sampleBlur(uv - oy) * 0.125;
      sum += sampleBlur(uv + uBlurOffset) * 0.0625;
      sum += sampleBlur(uv - uBlurOffset) * 0.0625;
      sum += sampleBlur(uv + vec2(uBlurOffset.x, -uBlurOffset.y)) * 0.0625;
      sum += sampleBlur(uv + vec2(-uBlurOffset.x, uBlurOffset.y)) * 0.0625;

      gl_FragColor = sum;
    }")
  public function new(offsetX:Float = 0.04, offsetY:Float = 0.01)
  {
    super();

    #if !macro
    uBlurOffset.value = [offsetX, offsetY];
    #end
  }
}
